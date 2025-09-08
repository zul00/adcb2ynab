#!/usr/bin/env python

import yaml
import pandas as pd
from pathlib import Path

import argparse


class Classifier:
    def __init__(self, yaml_file="mapping.yaml"):
        self.yaml_file = Path(yaml_file)
        if self.yaml_file.exists():
            with open(self.yaml_file, "r") as f:
                self.mapping = yaml.safe_load(f) or {}
        else:
            self.mapping = {}

    def save_mapping(self):
        with open(self.yaml_file, "w") as f:
            yaml.safe_dump(self.mapping, f, allow_unicode=True,
                           sort_keys=True, width=120)

    def get_mapping(self, memo):
        """Find mapping for given memo if exists"""
        for parent, children in self.mapping.items():
            for child, entries in children.items():
                if memo in entries:
                    return parent, child, entries[memo]
        return None

    def ask_user(self, memo, suggested_payee=None):
        """Ask user to classify unmapped memo"""
        print(f"\n🆕 New transaction found: {memo}")
        parent = input(
            "  Enter top-level category (e.g. Frequent, Non-Monthly, Kids): ").strip()
        child = input(
            "  Enter subcategory (e.g. Groceries, Transportation): ").strip()
        payee = input(f"  Enter payee name [{suggested_payee or memo}]: ").strip(
        ) or suggested_payee or memo

        # Create nested structure if missing
        self.mapping.setdefault(parent, {})
        self.mapping[parent].setdefault(child, {})

        # Save new mapping
        self.mapping[parent][child][memo] = payee
        self.save_mapping()
        print(f"✅ Added mapping: {parent} > {child} > {memo} → {payee}")

        return parent, child, payee

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        """Classify DataFrame interactively"""
        categories, payees = [], []

        for _, row in df.iterrows():
            memo = str(row["Memo"]).strip()
            mapped = self.get_mapping(memo)

            if mapped:
                parent, child, payee = mapped
            else:
                parent, child, payee = self.ask_user(memo, row.get("Payee"))

            categories.append(f"{parent}:{child}")
            payees.append(payee)

        df["Category"] = categories
        df["Payee_Clean"] = payees
        return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Classify CSV transactions using YAML categories.")
    parser.add_argument("yaml", type=str, help="Path to categories YAML file.")
    parser.add_argument(
        "csv", type=str, help="Path to CSV file (output from converter.py).")
    parser.add_argument("--out", type=str, default=None,
                        help="Optional path to save classified CSV.")

    args = parser.parse_args()

    clf = Classifier(args.yaml)
    df = pd.read_csv(args.csv)

    df = clf.classify(df)

    df.to_csv(args.out, index=False)
    print("\n✅ Classification complete. Saved to classified_statement.csv")
