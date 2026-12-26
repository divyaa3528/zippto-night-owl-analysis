import pandas as pd

orders = pd.read_csv("Data/Raw/orders.csv")

print(orders.head())
print("Dataset Shape:", orders.shape)
print("Column Names:", orders.columns.tolist())

print("\nMissing Values:")
print(orders.isnull().sum())

print("\nOrder Status Counts:")
print(orders["status"].value_counts(dropna=False))

print("\nMissing Delivery Times by Status:")
print(
    orders[orders["delivered_minutes"].isnull()]
    ["status"]
    .value_counts()
)
print("\nDuplicate Order IDs:")
print(orders["order_id"].duplicated().sum())

duplicates = orders[orders["order_id"].duplicated(keep=False)]

print("\nDuplicate Records:")
print(duplicates.head(10).to_string(index=False))

print("\nExact Duplicate Rows:")
print(orders.duplicated().sum())

print("\nSource System Counts:")
print(orders["source_system"].value_counts(dropna=False))

print("\nTimestamp Examples by Source:")
print(
    orders.groupby("source_system")["created_at"]
    .head(5)
    .to_string(index=False)
)

print("\nTimestamp Format Check:")

print(
    orders.groupby("source_system")["created_at"]
    .apply(lambda x: x.astype(str).str.contains("Z").sum())
)
print("\nTest Order Counts:")
print(orders["is_test"].value_counts(dropna=False))
print("\nUnique City Names:")
print(sorted(orders["city"].dropna().unique()))

print("\nCity Name Counts:")
print(orders["city"].value_counts())

print("\nMissing Order IDs:")
print(orders["order_id"].isnull().sum())