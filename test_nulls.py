import pandas as pd
from pathlib import Path

files = list(Path("data/raw").glob("*_reviews_raw.csv"))
df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)

# How many null?
total = len(df)
null_count = df["app_version"].isna().sum()
print(f"Null app_version: {null_count:,} of {total:,} ({null_count/total*100:.1f}%)")

# Is it concentrated in specific banks?
print("\nNull app_version by bank:")
print(df.groupby("bank")["app_version"].apply(lambda x: x.isna().sum()))

# Is it concentrated in specific years?
df["review_date"] = pd.to_datetime(df["review_date"], errors="coerce", utc=True)
df["review_year"] = df["review_date"].dt.year
print("\nNull app_version by year:")
print(df.groupby("review_year")["app_version"].apply(lambda x: x.isna().sum()))