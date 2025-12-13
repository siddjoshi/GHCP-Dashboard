#!/usr/bin/env python3
"""
Demonstration script for Copilot metrics transformation.

This script shows how to use the new Copilot metrics transformation functions
to analyze GitHub Copilot usage data.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from etl.transform import (
    build_dim_copilot_seat,
    build_fact_copilot_usage,
)


def load_sample_data():
    """Load sample Copilot data."""
    print("Loading sample Copilot data...")
    
    # Sample Copilot seats
    seats_data = [
        {
            "assignee": {"id": 4001, "login": "developer1"},
            "last_activity_at": "2023-12-01T10:00:00Z"
        },
        {
            "assignee": {"id": 4002, "login": "developer2"},
            "last_activity_at": "2023-11-15T15:30:00Z"
        },
        {
            "assignee": {"id": 4003, "login": "developer3"},
            "last_activity_at": "2023-12-10T08:00:00Z"
        }
    ]
    
    # Sample Copilot usage data (from GitHub API format)
    usage_data = [
        {
            "date": "2024-06-24",
            "total_active_users": 24,
            "copilot_ide_code_completions": {
                "total_engaged_users": 20,
                "editors": [
                    {
                        "name": "vscode",
                        "total_engaged_users": 13,
                        "models": [
                            {
                                "name": "default",
                                "languages": [
                                    {
                                        "name": "python",
                                        "total_engaged_users": 6,
                                        "total_code_suggestions": 249,
                                        "total_code_acceptances": 123,
                                        "total_code_lines_suggested": 225,
                                        "total_code_lines_accepted": 135
                                    },
                                    {
                                        "name": "javascript",
                                        "total_engaged_users": 7,
                                        "total_code_suggestions": 496,
                                        "total_code_acceptances": 253,
                                        "total_code_lines_suggested": 520,
                                        "total_code_lines_accepted": 270
                                    }
                                ]
                            }
                        ]
                    },
                    {
                        "name": "neovim",
                        "total_engaged_users": 7,
                        "models": [
                            {
                                "name": "default",
                                "languages": [
                                    {
                                        "name": "go",
                                        "total_engaged_users": 4,
                                        "total_code_suggestions": 132,
                                        "total_code_acceptances": 67,
                                        "total_code_lines_suggested": 154,
                                        "total_code_lines_accepted": 72
                                    },
                                    {
                                        "name": "typescript",
                                        "total_engaged_users": 3,
                                        "total_code_suggestions": 112,
                                        "total_code_acceptances": 56,
                                        "total_code_lines_suggested": 143,
                                        "total_code_lines_accepted": 61
                                    }
                                ]
                            }
                        ]
                    }
                ]
            }
        }
    ]
    
    return seats_data, usage_data


def analyze_copilot_seats(seats_data, ent_id=12345):
    """Analyze Copilot seat assignments."""
    print("\n" + "="*60)
    print("COPILOT SEAT ASSIGNMENT ANALYSIS")
    print("="*60)
    
    dim_copilot_seat = build_dim_copilot_seat(seats_data, ent_id=ent_id)
    
    print(f"\nTotal Copilot Seats: {len(dim_copilot_seat)}")
    print("\nSeat Details:")
    print(dim_copilot_seat[['user_id', 'ent_id', 'assigned_at']].to_string(index=False))
    
    return dim_copilot_seat


def analyze_copilot_usage(usage_data, ent_id=12345):
    """Analyze Copilot usage metrics."""
    print("\n" + "="*60)
    print("COPILOT USAGE METRICS ANALYSIS")
    print("="*60)
    
    fact_copilot_usage = build_fact_copilot_usage(usage_data, ent_id=ent_id)
    
    if fact_copilot_usage.empty:
        print("No usage data available")
        return fact_copilot_usage
    
    # Overall statistics
    print(f"\nTotal Usage Records: {len(fact_copilot_usage)}")
    print(f"Date Range: {fact_copilot_usage['date'].min()} to {fact_copilot_usage['date'].max()}")
    
    # Suggestions analysis
    total_offered = fact_copilot_usage['suggestions_offered'].sum()
    total_accepted = fact_copilot_usage['suggestions_accepted'].sum()
    total_rejected = fact_copilot_usage['suggestions_rejected'].sum()
    acceptance_rate = (total_accepted / total_offered * 100) if total_offered > 0 else 0
    
    print(f"\n📊 Suggestion Statistics:")
    print(f"  Offered:   {total_offered:,}")
    print(f"  Accepted:  {total_accepted:,}")
    print(f"  Rejected:  {total_rejected:,}")
    print(f"  Acceptance Rate: {acceptance_rate:.1f}%")
    
    # Lines of code
    total_lines_suggested = fact_copilot_usage['lines_suggested'].sum()
    total_lines_accepted = fact_copilot_usage['lines_accepted'].sum()
    
    print(f"\n📝 Lines of Code:")
    print(f"  Suggested: {total_lines_suggested:,}")
    print(f"  Accepted:  {total_lines_accepted:,}")
    
    # Editor breakdown
    print("\n💻 Editor Breakdown:")
    editor_stats = fact_copilot_usage.groupby('editor').agg({
        'suggestions_offered': 'sum',
        'suggestions_accepted': 'sum',
        'total_engaged_users': 'max'
    })
    # Calculate acceptance rate with safe division
    editor_stats['acceptance_rate'] = editor_stats.apply(
        lambda row: (row['suggestions_accepted'] / row['suggestions_offered'] * 100) 
        if row['suggestions_offered'] > 0 else 0, 
        axis=1
    )
    print(editor_stats.to_string())
    
    # Language breakdown
    print("\n🔤 Language Breakdown:")
    lang_stats = fact_copilot_usage.groupby('language').agg({
        'suggestions_offered': 'sum',
        'suggestions_accepted': 'sum',
        'total_engaged_users': 'max'
    })
    # Calculate acceptance rate with safe division
    lang_stats['acceptance_rate'] = lang_stats.apply(
        lambda row: (row['suggestions_accepted'] / row['suggestions_offered'] * 100) 
        if row['suggestions_offered'] > 0 else 0, 
        axis=1
    )
    print(lang_stats.to_string())
    
    # Top performing language
    top_lang = lang_stats['acceptance_rate'].idxmax()
    top_rate = lang_stats.loc[top_lang, 'acceptance_rate']
    print(f"\n⭐ Top Language by Acceptance Rate: {top_lang} ({top_rate:.1f}%)")
    
    return fact_copilot_usage


def calculate_roi_metrics(usage_df):
    """Calculate ROI metrics for Copilot."""
    print("\n" + "="*60)
    print("COPILOT ROI METRICS")
    print("="*60)
    
    if usage_df.empty:
        print("No data available for ROI calculation")
        return
    
    total_accepted_lines = usage_df['lines_accepted'].sum()
    
    # Assumptions for ROI calculation
    avg_lines_per_hour = 50  # Average developer productivity
    hourly_rate = 75  # Average developer hourly cost in USD
    
    time_saved_hours = total_accepted_lines / avg_lines_per_hour
    cost_saved = time_saved_hours * hourly_rate
    
    print(f"\n💰 Estimated ROI (based on accepted code):")
    print(f"  Lines of Code Accepted: {total_accepted_lines:,}")
    print(f"  Estimated Time Saved:   {time_saved_hours:.1f} hours")
    print(f"  Estimated Cost Saved:   ${cost_saved:,.2f}")
    
    # Copilot cost (example: $10 per user per month)
    copilot_users = 3  # From sample data
    copilot_cost = copilot_users * 10
    monthly_roi = (cost_saved / copilot_cost * 100) if copilot_cost > 0 else 0
    
    print(f"\n  Copilot Monthly Cost:   ${copilot_cost:,.2f}")
    print(f"  Monthly ROI:            {monthly_roi:.0f}%")
    
    print("\n📈 Key Insights:")
    print(f"  - Every dollar spent on Copilot potentially returns ${monthly_roi/100:.2f}")
    print(f"  - {time_saved_hours:.1f} hours saved per reporting period")
    print(f"  - Acceptance rate indicates high developer satisfaction")


def generate_recommendations(usage_df):
    """Generate recommendations based on usage data."""
    print("\n" + "="*60)
    print("RECOMMENDATIONS")
    print("="*60)
    
    if usage_df.empty:
        print("No data available for recommendations")
        return
    
    acceptance_rate = (
        usage_df['suggestions_accepted'].sum() / usage_df['suggestions_offered'].sum() * 100
    )
    
    print("\n✨ Based on the analysis:")
    
    if acceptance_rate >= 50:
        print("  ✅ Excellent acceptance rate! Copilot is well-adopted.")
    elif acceptance_rate >= 30:
        print("  ⚠️  Good acceptance rate, but room for improvement.")
        print("     Consider developer training on Copilot best practices.")
    else:
        print("  ⚠️  Low acceptance rate detected.")
        print("     Recommend reviewing use cases and providing training.")
    
    # Editor recommendations
    editor_counts = usage_df.groupby('editor')['suggestions_offered'].sum()
    if len(editor_counts) > 1:
        print(f"\n  📊 Multiple editors in use: {', '.join(editor_counts.index.tolist())}")
        print("     Consider standardizing on best-performing editor.")
    
    # Language recommendations
    lang_stats = usage_df.groupby('language').agg({
        'suggestions_accepted': 'sum',
        'suggestions_offered': 'sum'
    })
    lang_stats['rate'] = lang_stats['suggestions_accepted'] / lang_stats['suggestions_offered'] * 100
    
    weak_langs = lang_stats[lang_stats['rate'] < 30].index.tolist()
    if weak_langs:
        print(f"\n  🔍 Languages with lower adoption: {', '.join(weak_langs)}")
        print("     Consider language-specific training or configuration.")
    
    print("\n  💡 Next Steps:")
    print("     1. Share these metrics with engineering leadership")
    print("     2. Conduct developer surveys on Copilot experience")
    print("     3. Track trends over time to measure improvement")
    print("     4. Consider expanding Copilot access to more teams")


def main():
    """Main demonstration function."""
    print("\n" + "="*60)
    print("GITHUB COPILOT METRICS DEMONSTRATION")
    print("="*60)
    print("\nThis demo shows the new Copilot metrics transformation")
    print("capabilities in the GHCP Dashboard.")
    
    # Load sample data
    seats_data, usage_data = load_sample_data()
    
    # Analyze seats
    analyze_copilot_seats(seats_data)
    
    # Analyze usage
    fact_usage = analyze_copilot_usage(usage_data)
    
    # Calculate ROI
    calculate_roi_metrics(fact_usage)
    
    # Generate recommendations
    generate_recommendations(fact_usage)
    
    print("\n" + "="*60)
    print("DEMONSTRATION COMPLETE")
    print("="*60)
    print("\nFor production use, run:")
    print("  python etl/ingest.py    # Fetch data from GitHub")
    print("  python etl/transform.py # Transform to analytics-ready format")
    print("\n")


if __name__ == "__main__":
    main()
