"""
Transform Copilot user-level usage data into aggregated user summary format.

This module processes the raw copilot_usage_users.json data and creates
a user-aggregated summary CSV matching the copilot-user-usage.csv format.
"""

import json
import logging
import os
import pathlib
import sys
from typing import List, Dict, Any, Optional
from collections import defaultdict, Counter

import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def _load_json(path: str):
    """Load JSON file from path."""
    try:
        content = pathlib.Path(path).read_text(encoding='utf-8')
        return json.loads(content) if content else []
    except FileNotFoundError:
        logger.warning(f"File not found: {path}")
        return []
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in file {path}: {e}")
        return []


def aggregate_user_usage(usage_data: List[dict]) -> pd.DataFrame:
    """
    Aggregate daily user-level usage data into per-user summary statistics.
    
    Args:
        usage_data: List of daily user usage records from copilot_usage_users.json
        
    Returns:
        DataFrame with columns matching copilot-user-usage.csv format
    """
    if not usage_data:
        logger.info("No usage data to aggregate")
        return pd.DataFrame()
    
    # Group data by user
    user_data = defaultdict(lambda: {
        'user_login': '',
        'interactions': 0,
        'completions': 0,
        'acceptances': 0,
        'days_active': set(),
        'loc_suggested_add': 0,
        'loc_added': 0,
        'loc_deleted': 0,
        'models': Counter(),
        'languages': Counter(),
        'features': Counter(),
    })
    
    for record in usage_data:
        user_login = record.get('user_login')
        if not user_login:
            continue
        
        day = record.get('day')
        user_entry = user_data[user_login]
        user_entry['user_login'] = user_login
        
        # Track days active
        if day:
            user_entry['days_active'].add(day)
        
        # Aggregate metrics
        user_entry['interactions'] += record.get('user_initiated_interaction_count', 0)
        user_entry['completions'] += record.get('code_generation_activity_count', 0)
        user_entry['acceptances'] += record.get('code_acceptance_activity_count', 0)
        user_entry['loc_suggested_add'] += record.get('loc_suggested_to_add_sum', 0)
        user_entry['loc_added'] += record.get('loc_added_sum', 0)
        user_entry['loc_deleted'] += record.get('loc_deleted_sum', 0)
        
        # Extract feature usage
        totals_by_feature = record.get('totals_by_feature', [])
        for feature_data in totals_by_feature:
            feature = feature_data.get('feature', 'Unknown')
            count = feature_data.get('code_generation_activity_count', 0)
            user_entry['features'][feature] += count
        
        # Extract language usage
        totals_by_language_feature = record.get('totals_by_language_feature', [])
        for lang_data in totals_by_language_feature:
            language = lang_data.get('language', 'unknown')
            count = lang_data.get('code_generation_activity_count', 0)
            user_entry['languages'][language] += count
        
        # Extract model usage from totals_by_model_feature
        totals_by_model_feature = record.get('totals_by_model_feature', [])
        for model_data in totals_by_model_feature:
            model = model_data.get('model', 'unknown')
            count = model_data.get('code_generation_activity_count', 0)
            user_entry['models'][model] += count
    
    # Convert to list of dictionaries for DataFrame
    records = []
    for user_login, data in user_data.items():
        # Calculate acceptance rate
        completions = data['completions']
        acceptances = data['acceptances']
        acceptance_rate = (acceptances / completions * 100) if completions > 0 else 0
        
        # Determine top model, language, and feature
        top_model = data['models'].most_common(1)[0][0] if data['models'] else 'unknown'
        top_language = data['languages'].most_common(1)[0][0] if data['languages'] else 'unknown'
        
        # Map feature names to display format
        feature_map = {
            'code_completion': 'Code Completion',
            'chat': 'Ask',
            'agent': 'Agent', 
            'inline_chat': 'Inline Chat',
            'edits': 'Edit'
        }
        raw_top_feature = data['features'].most_common(1)[0][0] if data['features'] else 'Unknown'
        top_feature = feature_map.get(raw_top_feature, raw_top_feature.title() if raw_top_feature else 'Unknown')
        
        records.append({
            'Date ': '',  # Empty date column as shown in the CSV
            'user_login': user_login,
            'interactions': data['interactions'],
            'completions': data['completions'],
            'acceptances': data['acceptances'],
            'acceptance_rate': round(acceptance_rate, 2),
            'days_active': len(data['days_active']),
            'loc_suggested_add': data['loc_suggested_add'],
            'loc_added': data['loc_added'],
            'loc_deleted': data['loc_deleted'],
            'top_model': top_model,
            'top_language': top_language,
            'top_feature': top_feature,
        })
    
    # Create DataFrame and sort by user_login
    df = pd.DataFrame(records)
    if not df.empty:
        df = df.sort_values('user_login')
    
    logger.info(f"Aggregated usage for {len(df)} users")
    return df


def transform_user_usage(enterprise_slug: str, output_file: str = "copilot-user-usage.csv") -> int:
    """
    Transform user-level Copilot usage data into aggregated summary CSV.
    
    Args:
        enterprise_slug: The enterprise slug to process
        output_file: Output CSV file path
        
    Returns:
        Number of user records created
    """
    logger.info(f"Processing user usage for enterprise: {enterprise_slug}")
    
    # Load user-level usage data
    user_usage_path = f"raw/enterprise/{enterprise_slug}/copilot_usage_users.json"
    user_usage_data = _load_json(user_usage_path)
    
    if not user_usage_data:
        logger.warning(f"No user usage data found for {enterprise_slug}")
        return 0
    
    # Aggregate user usage
    df = aggregate_user_usage(user_usage_data)
    
    if df.empty:
        logger.warning("No user usage records generated")
        return 0
    
    # Write to CSV
    df.to_csv(output_file, index=False)
    logger.info(f"✓ Created {output_file} with {len(df)} user records")
    
    return len(df)


def main():
    """Main entry point for the user usage transformation."""
    # Get enterprise slug from environment or command line
    if len(sys.argv) > 1:
        enterprise_slug = sys.argv[1]
    else:
        # Try to get from config
        try:
            enterprises = _load_json("config/enterprises.json")
            if isinstance(enterprises, list) and enterprises:
                enterprise_slug = enterprises[0].get("slug")
            else:
                logger.error("No enterprise configuration found")
                sys.exit(1)
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            sys.exit(1)
    
    # Allow custom output file as second argument
    output_file = sys.argv[2] if len(sys.argv) > 2 else "copilot-user-usage.csv"
    
    logger.info(f"Starting user usage transformation for enterprise: {enterprise_slug}")
    count = transform_user_usage(enterprise_slug, output_file)
    
    logger.info(f"\n✅ Transformation complete! Generated {count} user records")


if __name__ == "__main__":
    main()
