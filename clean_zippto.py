import pandas as pd
import zipfile
from pathlib import Path

ZIP_FILE = "1797833337810-zippto_night_owl_v1.1.zip"
OUTPUT_DIR = Path("zippto_cleaned")
OUTPUT_DIR.mkdir(exist_ok=True)

# 1. Read the raw orders file directly from the ZIP folder.
with zipfile.ZipFile(ZIP_FILE) as z:
    orders = pd.read_csv(z.open("orders.csv"))

raw_rows = len(orders)

# 2. Standardise city names.
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad"
}
orders["city"] = (
    orders["city"].astype(str).str.strip().str.lower().map(city_map)
)

# 3. Convert timestamps to IST.
# Rows ending in Z are UTC. Timestamps without Z are already in IST.
raw_time = orders["created_at"].astype(str).str.strip()
has_utc_suffix = raw_time.str.endswith("Z")

orders["created_at_ist"] = pd.NaT
orders.loc[has_utc_suffix, "created_at_ist"] = (
    pd.to_datetime(raw_time[has_utc_suffix], utc=True)
      .dt.tz_convert("Asia/Kolkata")
      .dt.tz_localize(None)
)
orders.loc[~has_utc_suffix, "created_at_ist"] = pd.to_datetime(
    raw_time[~has_utc_suffix], errors="coerce"
)

# 4. Remove duplicate order rows. Keep one row per order_id.
duplicate_rows_removed = int(orders.duplicated(subset="order_id").sum())
orders = orders.drop_duplicates(subset="order_id", keep="first").copy()

# 5. Remove test orders.
test_rows_removed = int(orders["is_test"].fillna(False).sum())
orders = orders[~orders["is_test"].fillna(False)].copy()

# 6. Save the cleaned full data, delivered orders, and refunds separately.
orders = orders.drop(columns=["created_at"])
orders = orders.rename(columns={"created_at_ist": "created_at_ist"})

delivered = orders[orders["status"].eq("DELIVERED")].copy()
refunds = orders[orders["status"].eq("REFUNDED")].copy()

orders.to_csv(OUTPUT_DIR / "cleaned_orders_all_statuses.csv", index=False)
delivered.to_csv(OUTPUT_DIR / "cleaned_delivered_orders.csv", index=False)
refunds.to_csv(OUTPUT_DIR / "cleaned_refund_rows.csv", index=False)

# 7. Write a small audit summary so every cleaning decision is documented.
summary = f"""ZIPTO NIGHT OWL - CLEANING SUMMARY

Raw rows: {raw_rows:,}
Raw UTC-stamped rows (timestamps ending in Z): {int(has_utc_suffix.sum()):,}
Duplicate rows removed (duplicate order_id): {duplicate_rows_removed:,}
Test rows removed after deduplication: {test_rows_removed:,}
Cleaned rows (all statuses): {len(orders):,}
Delivered rows: {len(delivered):,}
Refund rows: {len(refunds):,}
Other statuses retained for audit: {int((~orders['status'].isin(['DELIVERED','REFUNDED'])).sum()):,}

Rules:
- UTC timestamps ending in Z were converted to Asia/Kolkata (IST).
- Timestamps without Z were treated as already in IST, as specified by the dataset README.
- City spellings were standardised to Bengaluru, Mumbai, Gurugram, and Hyderabad.
- Duplicate order_id rows were reduced to one row, keeping the first occurrence.
- Test orders were removed.
- Refund rows were retained separately; delivered orders were saved separately.
"""
(OUTPUT_DIR / "cleaning_summary.txt").write_text(summary, encoding="utf-8")

print(summary)
print("Files saved in:", OUTPUT_DIR.resolve())
