#!/usr/bin/env python

'''
Script to convert csv file to YNAB expected format

"Date", "Payee", "Memo", "Outflow", "Inflow"
'''

import argparse
import csv
import re
from pathlib import Path

import pandas as pd


class Converter():
    """docstring for Converter."""

    def __init__(self, inpath):
        self.inpath = Path(inpath)

    def _is_date(self, value: str) -> bool:
        # Check if first column is date
        re_date = re.compile(r"\d{2}/\d{2}/\d{4}")
        if re_date.match(value):
            return True
        else:
            return False

    def get_update_date(self, input_file):
        re_update_date = re.compile(r"^.*To (\d{2})/(\d{2})/(\d{4})")

        with open(input_file, "r") as infile:
            reader = csv.reader(infile)
            for row in reader:
                for column in row:
                    str = re_update_date.match(column)
                    if str is not None:
                        day = str[1]
                        month = str[2]
                        year = str[3]

        return year, month, day

    def process_cc_data_df(self, row):
        outflow = 0
        inflow = 0
        if row.Dir == "CR":
            inflow = row.Val
        elif row.Dir == "DR":
            outflow = row.Val

        return pd.Series([inflow, outflow])

    def convert(self):
        year, month, date = self.get_update_date(self.inpath)
        outpath = Path(
            f"output_{self.inpath.stem}_{year}{month}{date}{self.inpath.suffix}")

        print(f"Converted data will be stored in: {outpath}")

        column_name = ["Date", "Payee", "Memo", "Inflow", "Outflow"]

        # Read and Convert into YNAB format
        if self.inpath.stem in ["diff_touchpoint", "diff_traveller"]:
            csv_df = pd.read_csv(str(self.inpath.resolve()),
                                 names=["Date", "Memo", "Dir", "Val"],
                                 dtype={'Val': str}
                                 )
            df = pd.DataFrame(csv_df, columns=column_name[:3])
            df[column_name[3:]] = csv_df.apply(self.process_cc_data_df, axis=1)

        else:
            csv_df = pd.read_csv(str(self.inpath.resolve()),
                                 names=["_Date", "Date", "Ref", "Memo",
                                        "Outflow", "Inflow", "Balance"],
                                 dtype={'Outflow': str, 'Inflow': str}
                                 )

            df = pd.DataFrame(csv_df, columns=column_name)

        # Drop invalid rows
        df = df.fillna('')
        df = df[df["Date"].apply(self._is_date)].reset_index(drop=True)

        # Store dataframe into the file
        df.to_csv(outpath, index=False)
        print(df)


def main():
    parser = argparse.ArgumentParser(description='Parse')
    parser.add_argument('path', type=str, help='Path to the csv file.')

    args = parser.parse_args()

    converter = Converter(args.path)
    converter.convert()


if __name__ == "__main__":
    main()
