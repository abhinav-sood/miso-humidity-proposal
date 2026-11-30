import pandas as pd
for y in (2023, 2024):
    d = pd.read_csv(f"../../data/raw/miso_load_{y}_raw.csv", parse_dates=["interval_start_utc"])
    full = pd.date_range(d.interval_start_utc.min(), d.interval_start_utc.max(), freq="5min")
    miss = full.difference(pd.DatetimeIndex(d.interval_start_utc))
    print(y, "missing 5-min rows:", len(miss), "| duplicates:", d.interval_start_utc.duplicated().sum())
    print(pd.Series(miss.date).value_counts().sort_index().to_string())