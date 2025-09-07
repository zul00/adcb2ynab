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
            for key, mapping in self.categories.items():
                # __import__('ipdb').set_trace()
                if key.lower() in desc.lower():
                    return mapping["category"], mapping["payee"]
            return "Uncategorized", desc  # default fallback

        # __import__('ipdb').set_trace()
        df[["Category", "Payee"]] = df.apply(
            lambda row: pd.Series(map_class(row["Memo"])),
            axis=1
        )
        # __import__('ipdb').set_trace()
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
    __import__('ipdb').set_trace()
    print(df.head())
