#!/usr/bin/env python3
"""
Configuration Validation Script

This script validates the configuration files for the GHCP Dashboard solution.
"""

import json
import pathlib
import sys
from typing import Dict, Tuple


class ConfigValidator:
    """Validator for configuration files."""

    def __init__(self):
        self.errors = []
        self.warnings = []

    def add_error(self, message: str):
        """Add an error message."""
        self.errors.append(f"ERROR: {message}")

    def add_warning(self, message: str):
        """Add a warning message."""
        self.warnings.append(f"WARNING: {message}")

    def validate_json_file(self, filepath: str) -> Tuple[bool, Dict]:
        """Validate that a file contains valid JSON."""
        try:
            path = pathlib.Path(filepath)
            if not path.exists():
                self.add_error(f"File not found: {filepath}")
                return False, {}
            
            data = json.loads(path.read_text())
            return True, data
        except json.JSONDecodeError as e:
            self.add_error(f"Invalid JSON in {filepath}: {e}")
            return False, {}
        except Exception as e:
            self.add_error(f"Error reading {filepath}: {e}")
            return False, {}

    def validate_enterprises_config(self, filepath: str) -> bool:
        """Validate the enterprises configuration file."""
        print(f"\nValidating enterprises config: {filepath}")
        
        valid, data = self.validate_json_file(filepath)
        if not valid:
            return False

        if not isinstance(data, list):
            self.add_error("Enterprises config must be a list")
            return False

        for idx, ent in enumerate(data):
            prefix = f"Enterprise #{idx + 1}"
            
            required_fields = ["slug", "api_url", "type"]
            for field in required_fields:
                if field not in ent:
                    self.add_error(f"{prefix}: Missing required field '{field}'")

        return len(self.errors) == 0

    def validate_secrets_config(self, filepath: str) -> bool:
        """Validate the secrets configuration file."""
        print(f"\nValidating secrets config: {filepath}")
        
        valid, data = self.validate_json_file(filepath)
        if not valid:
            return False

        if "ent_tokens" not in data:
            self.add_error("Missing required field 'ent_tokens'")

        if "storage" not in data:
            self.add_error("Missing required field 'storage'")

        return len(self.errors) == 0

    def print_results(self):
        """Print validation results."""
        print("\n" + "=" * 60)
        print("VALIDATION RESULTS")
        print("=" * 60)
        
        if self.warnings:
            print(f"\nWarnings ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"  {warning}")
        
        if self.errors:
            print(f"\nErrors ({len(self.errors)}):")
            for error in self.errors:
                print(f"  {error}")
            print("\nValidation FAILED")
            return False
        else:
            print("\nValidation PASSED")
            return True


def main():
    """Main validation function."""
    print("=" * 60)
    print("GHCP Dashboard Configuration Validator")
    print("=" * 60)
    
    validator = ConfigValidator()
    
    config_dir = pathlib.Path("config")
    
    validator.validate_enterprises_config(str(config_dir / "enterprises.json"))
    validator.validate_secrets_config(str(config_dir / "secrets.example.json"))
    
    success = validator.print_results()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
