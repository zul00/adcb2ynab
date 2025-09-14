#!/usr/bin/env python

import yaml
import pandas as pd
from pathlib import Path

import argparse


class InteractiveClassifier:
    def __init__(self, yaml_file="mapping.yaml"):
        self.yaml_file = Path(yaml_file)
        self.skip_all = False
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
        """Ask user to classify unmapped memo, with global skip"""
        print(f"\n🆕 New transaction found: {memo}")
        print("  (Type 's' to skip ALL remaining transactions this session)")

        parent = input("  Enter top-level category (or 's' to skip all): ").strip()
        if parent.lower() == "s":
            self.skip_all = True
            return "Uncategorized", "Uncategorized", memo

        # normal single-transaction skip (press Enter to skip just this one)
        if not parent:
            print("⏭️ Skipped this transaction only")
            return "Uncategorized", "Uncategorized", memo

        child = input("  Enter subcategory: ").strip()
        if not child:
            print("⏭️ Skipped this transaction only")
            return "Uncategorized", "Uncategorized", memo

        payee = input(f"  Enter payee name [{suggested_payee or memo}]: ").strip() or suggested_payee or memo
        key = input(f"  Enter match key [{memo}]: ").strip() or memo

        self.mapping.setdefault(parent, {}).setdefault(child, {})
        self.mapping[parent][child][key] = payee
        self.save_mapping()
        print(f"✅ Added mapping: {parent} > {child} > {key} → {payee}")

        return parent, child, payee

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        total = len(df)
        pre_labeled = sum(bool(self.find_mapping(str(row["Memo"]).strip()))
                          for _, row in df.iterrows())
        labeled = pre_labeled
        print(
            f"🔍 Found {pre_labeled}/{total} already labeled from mapping.yaml")

        categories, payees = [], []

        for _, row in df.iterrows():
            memo = str(row["Memo"]).strip()

            # Find map if exists
            mapped = self.find_mapping(memo)

            if mapped:
                parent, child, payee = mapped
            else:
                if self.skip_all:   # user already chose to skip all
                    parent, child, payee = "Uncategorized", "Uncategorized", memo
                else:
                    print(
                        f"\nProgress: {labeled}/{total} labeled, {total - labeled} unlabeled")
                    parent, child, payee = self.ask_user(
                        memo, row.get("Payee"))
                    if self.skip_all:  # break out after current row
                        parent, child, payee = "Uncategorized", "Uncategorized", memo

                if parent != "Uncategorized" and not self.skip_all:
                    labeled += 1

            categories.append(f"{parent}:{child}")
            payees.append(payee)

            if self.skip_all:
                # mark all remaining as Uncategorized and exit loop
                remaining = total - len(categories)
                print(
                    f"⏩ Global skip activated. Skipping {remaining} remaining transactions.")
                break

        # Fill remaining rows if skipped mid-loop
        while len(categories) < total:
            categories.append("Uncategorized:Uncategorized")
            payees.append(df.iloc[len(categories)-1]["Memo"])

        print(f"\n🎯 Final progress: {labeled}/{total} labeled")
        df["Category"] = categories
        df["Payee_Clean"] = payees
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

    clf = InteractiveClassifier(args.yaml)
    df = pd.read_csv(args.csv)

    df = clf.classify(df)

    df.to_csv(args.out, index=False)
    print("\n✅ Classification complete. Saved to classified_statement.csv")
