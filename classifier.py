#!/usr/bin/env python

import yaml
import pandas as pd
from pathlib import Path

import argparse


class Classifier:
    def __init__(self, categories_file: str = "categories.yaml"):
        self.categories_file = Path(categories_file)
        self.categories = {}
        self.load_categories()

    def load_categories(self):
        """Load mapping rules from YAML."""
        if not self.categories_file.exists():
            raise FileNotFoundError(
                f"Categories file not found: {self.categories_file}")
        with open(self.categories_file, "r", encoding="utf-8") as f:
            self.categories = yaml.safe_load(f)

    def classify(self, df: pd.DataFrame) -> pd.DataFrame:
        """Update DataFrame with Category + Payee based on Memo/Description."""

        def map_class(desc: str):
            desc_l = str(desc).lower()
            matches = []

            # Check all categories and keywords
            for category, mappings in self.categories.items():
                for key, payee in mappings.items():
                    if key.lower() in desc_l:
                        matches.append((category, payee, key))

            if len(matches) == 0:
                return "Uncategorized", ""
            elif len(matches) == 1:
                category, payee, _ = matches[0]
                return category, payee
            else:
                # Multiple matches → warn user
                print(f"⚠️ Warning: Multiple matches for '{desc}': {matches}")
                # Pick the first one by default
                category, payee, _ = matches[0]
                return category, payee

        df[["Category", "Payee"]] = df.apply(
            lambda row: pd.Series(map_class(row["Memo"])),
            axis=1
        )
        return df

    def classify_file(self, inpath: str, outpath: str = None) -> pd.DataFrame:
        """Load a CSV, classify, and save updated CSV."""
        df = pd.read_csv(inpath)

        df = self.classify(df)

        if outpath:
            df.to_csv(outpath, index=False)
            print(f"✅ Classified CSV saved to: {outpath}")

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

    classifier = Classifier(args.yaml)
    df = classifier.classify_file(args.csv, args.out)

    df.to_csv("test.csv", index=False)

    print("Preview of classified data:")
    print(df.head())
