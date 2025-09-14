#!/usr/bin/env python

import yaml
import pandas as pd
from pathlib import Path

import argparse


import yaml
import pandas as pd
from pathlib import Path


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

    def find_mapping(self, memo):
        """Find best mapping (exact or fuzzy) for a memo"""
        matches = []

        for parent, children in self.mapping.items():
            for child, entries in children.items():
                for key, payee in entries.items():
                    if key.lower() == memo.lower():
                        return parent, child, payee  # exact match
                    if key.lower() in memo.lower():  # fuzzy / substring match
                        matches.append((parent, child, payee, key))

        if len(matches) == 1:
            return matches[0][:3]  # one fuzzy match → accept
        elif len(matches) > 1:
            print(f"\n⚠️ Multiple matches found for '{memo}':")
            for i, (parent, child, payee, key) in enumerate(matches, 1):
                print(f"  [{i}] {parent}:{child} ({key} → {payee})")
            choice = input(
                "Select best match (or press Enter to create new): ").strip()
            if choice.isdigit() and 1 <= int(choice) <= len(matches):
                return matches[int(choice)-1][:3]

        return None  # no match

    def ask_user(self, memo, suggested_payee=None):
        """Ask user to classify unmapped memo, with skip option"""
        print(f"\n🆕 New transaction found: {memo}")
        print("  (Press Enter or type 's' at any step to skip this transaction)")

        parent = input(
            "  Enter top-level category (e.g. Frequent, Non-Monthly, Kids): ").strip()
        if not parent or parent.lower() == "s":
            print("⏭️ Skipped")
            return "", "", ""

        child = input(
            "  Enter subcategory (e.g. Groceries, Transportation): ").strip()
        if not child or child.lower() == "s":
            print("⏭️ Skipped")
            return "", "", ""

        payee = input(
            f"  Enter payee name [{suggested_payee or memo}]: ").strip()
        if not payee or payee.lower() == "s":
            print("⏭️ Skipped")
            return "", "", ""
        else:
            payee = payee or suggested_payee or memo

        key = input(
            f"  Enter match key (substring to recognize this vendor) [{memo}]: ").strip()
        if not key or key.lower() == "s":
            print("⏭️ Skipped")
            return "", "", ""
        else:
            key = key or memo

        # Create nested structure if missing
        self.mapping.setdefault(parent, {})
        self.mapping[parent].setdefault(child, {})

        # Save new mapping
        self.mapping[parent][child][key] = payee
        self.save_mapping()
        print(f"✅ Added mapping: {parent} > {child} > {key} → {payee}")

        return parent, child, payee

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        """Classify DataFrame interactively with progress based on YAML mapping"""

        categories, payees = [], []

        total = len(df)

        # Pre-check which are already labeled
        pre_labeled = 0
        for _, row in df.iterrows():
            memo = str(row["Memo"]).strip()
            if self.find_mapping(memo):
                pre_labeled += 1

        labeled = pre_labeled
        print(
            f"🔍 Found {pre_labeled}/{total} already labeled from mapping.yaml")

        for idx, row in df.iterrows():
            memo = str(row["Memo"]).strip()
            mapped = self.find_mapping(memo)

            if mapped:
                parent, child, payee = mapped
            else:
                print(
                    f"\nProgress: {labeled}/{total} labeled, {total - labeled} unlabeled")
                parent, child, payee = self.ask_user(memo, row.get("Payee"))

                print(parent, child, payee)
                if parent != "Uncategorized":
                    labeled += 1

            categories.append(f"{parent}:{child}")
            payees.append(payee)

        print(f"\n🎯 Final progress: {labeled}/{total} labeled")
        df["Category"] = categories
        df["Payee"] = payees
        return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Classify CSV transactions using YAML categories.")
    parser.add_argument("yaml", type=str, help="Path to categories YAML file.")
    parser.add_argument(
        "csv", type=str, help="Path to CSV file (output from converter.py).")
    parser.add_argument("--out", type=str, default="classified_statement.csv",
                        help="Optional path to save classified CSV.")

    args = parser.parse_args()

    clf = Classifier(args.yaml)
    df = pd.read_csv(args.csv)

    df = clf.classify(df)

    df.to_csv(args.out, index=False)
    print("\n✅ Classification complete. Saved to classified_statement.csv")
