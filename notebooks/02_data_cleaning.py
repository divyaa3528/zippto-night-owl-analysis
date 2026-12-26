
import pandas as pd

# Load original dataset
orders = pd.read_csv("Data/Raw/orders.csv")

# Create a working copy
cleaned_orders = orders.copy()

print("Original rows:", len(orders))

# Remove exact duplicate rows
cleaned_orders = cleaned_orders.drop_duplicates()

print("Rows after removing exact duplicates:", len(cleaned_orders))

# Remove test orders
cleaned_orders = cleaned_orders[cleaned_orders["is_test"] == False]

print("Rows after removing test orders:", len(cleaned_orders))

# Standardise city names
cleaned_orders["city"] = cleaned_orders["city"].str.strip()

city_mapping = {
    "BLR": "Bengaluru",
    "Bangalore": "Bengaluru",
    "Bengaluru": "Bengaluru",
    "bengaluru": "Bengaluru",
    "Bombay": "Mumbai",
    "Mumbai": "Mumbai",
    "mumbai": "Mumbai",
    "Gurgaon": "Gurugram",
    "Gurugram": "Gurugram",
    "gurugram": "Gurugram",
    "Hyd": "Hyderabad",
    "Hyderabad": "Hyderabad",
    "hyderabad": "Hyderabad"
}

cleaned_orders["city"] = cleaned_orders["city"].map(city_mapping)

print("\nStandardised City Counts:")
print(cleaned_orders["city"].value_counts())

# Preserve original timestamp
cleaned_orders["created_at_original"] = cleaned_orders["created_at"]

# Convert app timestamps (assumed IST)
app_mask = cleaned_orders["source_system"] == "app"

app_times = pd.to_datetime(
    cleaned_orders.loc[app_mask, "created_at"]
).dt.tz_localize("Asia/Kolkata")

# Convert legacy POS timestamps (UTC to IST)
legacy_mask = cleaned_orders["source_system"] == "legacy_pos"

legacy_times = pd.to_datetime(
    cleaned_orders.loc[legacy_mask, "created_at"],
    utc=True
).dt.tz_convert("Asia/Kolkata")

# Combine timestamps into one column
cleaned_orders["created_at_ist"] = pd.concat([
    app_times,
    legacy_times
]).sort_index()

print("\nTimestamp Conversion Check:")
print(
    cleaned_orders[
        ["source_system", "created_at_original", "created_at_ist"]
    ].head(10).to_string(index=False)
)
print("\nMissing Converted Timestamps:")
print(cleaned_orders["created_at_ist"].isna().sum())

print("\nConverted Timestamp Data Type:")
print(cleaned_orders["created_at_ist"].dtype)
# Remove verified duplicate order IDs
rows_before = len(cleaned_orders)

cleaned_orders = cleaned_orders.drop_duplicates(
    subset="order_id",
    keep="first"
).copy()

rows_removed = rows_before - len(cleaned_orders)

print("\nDuplicate Order ID Cleaning:")
print("Rows before:", rows_before)
print("Duplicate rows removed:", rows_removed)
print("Rows after:", len(cleaned_orders))
print("Unique order IDs:", cleaned_orders["order_id"].nunique())
# Save cleaned data
output_path = "Data/processed/cleaned_orders.csv"

cleaned_orders.to_csv(output_path, index=False)

print("\nCleaned data saved successfully!")
print("File location:", output_path)
# Investigate repeated order IDs
duplicate_orders = cleaned_orders[
    cleaned_orders.duplicated(subset="order_id", keep=False)
].sort_values("order_id")

print("\nRepeated Order ID Summary:")
print("Repeated rows:", len(duplicate_orders))
print("Unique repeated order IDs:", duplicate_orders["order_id"].nunique())

print("\nStatus of Repeated Orders:")
print(duplicate_orders["status"].value_counts())

print("\nSample Repeated Orders:")
print(duplicate_orders[
    ["order_id", "status", "gmv", "created_at_ist", "source_system"]
].head(20).to_string(index=False))
# Compare repeated order IDs, ignoring source-system differences
comparison_columns = [
    col for col in cleaned_orders.columns
    if col not in ["source_system", "created_at", "created_at_original"]
]

comparison = duplicate_orders.groupby("order_id")[comparison_columns].nunique(
    dropna=False
)

identical_ids = comparison.le(1).all(axis=1)

print("\nDuplicate Verification:")
print("Repeated IDs with matching order details:", identical_ids.sum())
print("Repeated IDs with different order details:", (~identical_ids).sum())

print("\nExamples of IDs with different details:")
print(duplicate_orders[
    duplicate_orders["order_id"].isin(identical_ids[~identical_ids].index)
][["order_id", "status", "gmv", "source_system"]].head(10).to_string(index=False))
# Check missing values in each column
print("\nMissing Values by Column:")
print(cleaned_orders.isnull().sum().sort_values(ascending=False))

print("\nStatus-wise Missing Delivered Minutes:")
print(
    cleaned_orders.groupby("status")["delivered_minutes"]
    .apply(lambda x: x.isnull().sum())
)
# Create a separate dataset for delivered orders
delivered_orders = cleaned_orders[
    cleaned_orders["status"] == "DELIVERED"
].copy()

print("\nDelivered Orders Summary:")
print("Delivered orders:", len(delivered_orders))
print("Unique order IDs:", delivered_orders["order_id"].nunique())
print("Missing delivery minutes:", delivered_orders["delivered_minutes"].isna().sum())

# Save delivered orders
delivered_orders.to_csv(
    "Data/processed/delivered_orders.csv",
    index=False
)

print("Delivered orders saved successfully!")
# Final Data Quality Summary

print("\n========== FINAL DATA QUALITY SUMMARY ==========")

print("Original rows:", len(orders))
print("After exact duplicate removal:", 339116)
print("After test order removal:", 338205)
print("After repeated order ID removal:", len(cleaned_orders))
print("Final delivered orders:", len(delivered_orders))

print("\nFinal unique order IDs:", cleaned_orders["order_id"].nunique())
print("Final repeated order IDs:", cleaned_orders["order_id"].duplicated().sum())

print("\nCity count:", cleaned_orders["city"].nunique())
print("Missing timestamps:", cleaned_orders["created_at_ist"].isna().sum())