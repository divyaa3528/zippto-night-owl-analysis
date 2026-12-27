import pandas as pd
import numpy as np

# Load cleaned delivered orders
df = pd.read_csv("Data/processed/delivered_orders.csv")

# Check the dataset
print("Dataset loaded successfully!")

print("\nDataset Shape:")
print(df.shape)

print("\nColumn Names:")
print(df.columns.tolist())

print("\nFirst 5 Records:")
print(df.head())
# Convert timestamp column to datetime
df["created_at_ist"] = pd.to_datetime(
    df["created_at_ist"],
    utc=True
).dt.tz_convert("Asia/Kolkata")

# Extract hour
df["order_hour"] = df["created_at_ist"].dt.hour

# Identify night and day orders
df["time_period"] = df["order_hour"].apply(
    lambda hour: "Night" if 0 <= hour < 4 else "Day"
)

# Identify orders since launch
launch_date = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

df["since_launch"] = df["created_at_ist"] >= launch_date

# Verify new columns
print("\nTime Period Counts:")
print(df["time_period"].value_counts())

print("\nOrders Since Launch:")
print(df["since_launch"].value_counts())
# Filter orders since launch
launch_df = df[df["since_launch"]].copy()

# Count night and day orders
period_counts = launch_df["time_period"].value_counts()

night_orders = period_counts.get("Night", 0)
day_orders = period_counts.get("Day", 0)
total_orders = len(launch_df)

# Calculate night order share
night_share = (night_orders / total_orders) * 100

print("\n========== NIGHT ORDER SHARE SINCE LAUNCH ==========")

print("Total orders:", total_orders)
print("Night orders:", night_orders)
print("Day orders:", day_orders)
print("Night order share:", round(night_share, 2), "%")
# Calculate AOV for night and day orders since launch
aov_by_period = launch_df.groupby("time_period")["gmv"].mean()

print("\n========== NIGHT VS DAY AOV ==========")
print(aov_by_period.round(2))

# Calculate on-time delivery
launch_df["on_time"] = (
    launch_df["delivered_minutes"] <= launch_df["promised_minutes"]
)

# Calculate on-time percentage by time period
on_time_rate = launch_df.groupby("time_period")["on_time"].mean() * 100

print("\n========== ON-TIME DELIVERY RATE ==========")
print(on_time_rate.round(2))

import json

# Load cost files
with open("Data/Raw/cost_sheet.json", "r") as file:
    cost_data = json.load(file)

rider_cost_df = pd.read_csv(
    "Data/Raw/cost_rider_by_hour.csv"
)
print("\nRIDER COST FILE:")
print(rider_cost_df.head().to_string())
print(rider_cost_df.columns.tolist())

print("\n========== COST SHEET ==========")
print(cost_data)

print("\n========== RIDER COST DATA ==========")
print(rider_cost_df.head())

print("\nRider Cost Columns:")
print(rider_cost_df.columns.tolist())
# Load store data
stores_df = pd.read_csv("Data/Raw/stores.csv")

print("\n========== STORE DATA ==========")
print(stores_df.head())

print("\nStore Columns:")
print(stores_df.columns.tolist())

print("\nAll Rider Costs:")
print(rider_cost_df.to_string(index=False))
# Check night-enabled stores
print("\n========== STORE DETAILS ==========")
print(stores_df.head(10))

print("\nNight Enabled Store Counts:")
print(stores_df["night_enabled"].value_counts())

print("\nNight Enabled Stores:")
print(
    stores_df[stores_df["night_enabled"] == True]
    [["store_id", "city", "night_enabled"]]
)
# Check date range since launch
print("\n========== ANALYSIS DATE RANGE ==========")

print("First order date:", launch_df["created_at_ist"].min())
print("Last order date:", launch_df["created_at_ist"].max())

print("\nUnique order dates since launch:")
print(launch_df["created_at_ist"].dt.date.nunique())

# Create complete store-night combinations
night_stores = stores_df[
    stores_df["night_enabled"] == True
].copy()
analysis_dates = pd.date_range(
    start="2026-09-28",
    end="2026-11-22",
    freq="D"
).strftime("%Y-%m-%d")


# Create every store and every night combination
store_nights = pd.MultiIndex.from_product(
    [night_stores["store_id"], analysis_dates],
    names=["store_id", "order_date"]
).to_frame(index=False)

# Count actual night orders per store per date
launch_df["order_date"] = (
    launch_df["created_at_ist"]
    .dt.strftime("%Y-%m-%d")
)

night_orders_df = launch_df[
    launch_df["time_period"] == "Night"
]

store_night_orders = (
    night_orders_df.groupby(["store_id", "order_date"])
    .size()
    .reset_index(name="order_count")
)

# Include zero-order store-nights
store_nights = store_nights.merge(
    store_night_orders,
    on=["store_id", "order_date"],
    how="left"
)

store_nights["order_count"] = (
    store_nights["order_count"].fillna(0).astype(int)
)

# Calculate fixed store cost
store_nights["store_cost"] = 2300

print("\n========== STORE NIGHT COST ==========")
print("Total store-nights:", len(store_nights))
print("Zero-order store-nights:",
      (store_nights["order_count"] == 0).sum())
print("Total fixed store cost:",
      store_nights["store_cost"].sum())
# Calculate store cost per night order
store_nights["store_cost_per_order"] = (
    store_nights["store_cost"] /
    store_nights["order_count"]
)

# Merge rider cost with orders
launch_df = launch_df.merge(
    rider_cost_df,
    left_on="order_hour",
    right_on="hour",
    how="left"
)

# Merge allocated store cost with orders
launch_df = launch_df.merge(
    store_nights[
        ["store_id", "order_date", "store_cost_per_order"]
    ],
    on=["store_id", "order_date"],
    how="left"
)

# Day orders do not have night store cost
launch_df["store_cost_per_order"] = (
    launch_df["store_cost_per_order"].fillna(0)
)

# Calculate net revenue
launch_df["net_revenue"] = (
    0.22 * (launch_df["gmv"] - launch_df["discount"])
    + launch_df["delivery_fee"]
)

# Calculate contribution margin
launch_df["contribution_margin"] = (
    launch_df["net_revenue"]
    - launch_df["rider_cost_per_order"]
    - 7.0
    - launch_df["store_cost_per_order"]
)
# Export dashboard data
launch_df.to_csv(
    "Data/processed/dashboard_orders.csv",
    index=False
)

print("Dashboard data exported successfully!")

# Calculate average contribution margin by time period
cm_by_period = (
    launch_df.groupby("time_period")["contribution_margin"].mean()
)

print("\n========== CONTRIBUTION MARGIN PER ORDER ==========")
print(cm_by_period.round(2))
# Question 7: Night contribution margin by city
night_cm_by_city = (
    launch_df[launch_df["time_period"] == "Night"]
    .groupby("city")["contribution_margin"]
    .mean()
    .sort_values()
)

print("\n========== Q7: NIGHT CM BY CITY ==========")
print(night_cm_by_city.round(2))

# Question 8: Night repeat rate

night_customer_orders = (
    launch_df[launch_df["time_period"] == "Night"]
    .groupby("customer_id")["order_id"]
    .count()
)

total_night_customers = len(night_customer_orders)

repeat_night_customers = (
    night_customer_orders >= 2
).sum()

night_repeat_rate = (
    repeat_night_customers / total_night_customers
) * 100

print("\n========== Q8: NIGHT REPEAT RATE ==========")
print("Total night customers:", total_night_customers)
print("Repeat night customers:", repeat_night_customers)
print("Night repeat rate:", round(night_repeat_rate, 2), "%")

# Question 9: Inspect refund records

all_orders = pd.read_csv("Data/processed/cleaned_orders.csv")
# Q2: Net GMV by city since launch

all_orders["created_at_ist"] = pd.to_datetime(
    all_orders["created_at_ist"],
    utc=True
).dt.tz_convert("Asia/Kolkata")

# Original delivered orders since launch
original_orders = all_orders[
    (~all_orders["order_id"].str.endswith("-R")) &
    (all_orders["status"] == "DELIVERED") &
    (all_orders["created_at_ist"] >= launch_date)
].copy()

# Extract refund records
refund_rows = all_orders[
    all_orders["status"] == "REFUNDED"
].copy()

refund_rows["original_order_id"] = (
    refund_rows["order_id"].str.replace("-R", "", regex=False)
)

# Total refunds for each original order
refund_totals = (
    refund_rows.groupby("original_order_id")["gmv"]
    .sum()
    .reset_index(name="refund_gmv")
)

# Attach refunds to original orders
city_gmv = original_orders.merge(
    refund_totals,
    left_on="order_id",
    right_on="original_order_id",
    how="left"
)

city_gmv["refund_gmv"] = city_gmv["refund_gmv"].fillna(0)

# Calculate net GMV
city_gmv["net_gmv"] = (
    city_gmv["gmv"] + city_gmv["refund_gmv"]
)

# Rank cities
net_gmv_by_city = (
    city_gmv.groupby("city")["net_gmv"]
    .sum()
    .sort_values(ascending=False)
)

print("\n========== Q2: NET GMV BY CITY ==========")
print(net_gmv_by_city.round(2))

refund_df = all_orders[
    all_orders["status"] == "REFUNDED"
].copy()

print("\n========== Q9: REFUND DATA INSPECTION ==========")

print("Total refund records:", len(refund_df))

print("\nRefund GMV summary:")
print(refund_df["gmv"].describe())

print("\nSample refund records:")
print(
    refund_df[
        ["order_id", "customer_id", "created_at_original",
         "created_at_ist", "status", "gmv"]
    ].head(10)
)

# Match refund records with original delivered orders

refund_df["original_order_id"] = (
    refund_df["order_id"].str.replace("-R", "", regex=False)
)

original_orders = launch_df[
    ["order_id", "time_period", "city", "gmv"]
].copy()

refund_check = refund_df.merge(
    original_orders,
    left_on="original_order_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_original")
)

print("\n========== REFUND MATCHING CHECK ==========")

print("Total refund records:", len(refund_check))

print(
    "Matched original orders:",
    refund_check["time_period"].notna().sum()
)

print(
    "Unmatched refund records:",
    refund_check["time_period"].isna().sum()
)

print("\nRefund matching examples:")
print(
    refund_check[
        ["order_id_refund", "original_order_id",
         "time_period", "gmv_refund", "gmv_original"]
    ].head(10)
)
# Match refunds against all cleaned original orders

original_all_orders = all_orders[
    ~all_orders["order_id"].str.endswith("-R")
].copy()

refund_full_check = refund_df.merge(
    original_all_orders[
        ["order_id", "status", "created_at_ist", "gmv"]
    ],
    left_on="original_order_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_original")
)

# Full refund matching check

original_all_orders = all_orders[
    ~all_orders["order_id"].str.endswith("-R")
].copy()

refund_full_check = refund_df.merge(
    original_all_orders[
        ["order_id", "status", "created_at_ist", "gmv"]
    ],
    left_on="original_order_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_original")
)

print("\n========== FULL REFUND MATCHING CHECK ==========")

print(
    "Matched original orders:",
    refund_full_check["status_original"].notna().sum()
)

print(
    "Unmatched original orders:",
    refund_full_check["status_original"].isna().sum()
)

print("\nMatched original order statuses:")
print(
    refund_full_check["status_original"]
    .value_counts(dropna=False)
)
# Q9: Calculate refund rate by original order time

# Convert original order timestamp
refund_full_check["original_time"] = pd.to_datetime(
    refund_full_check["created_at_ist_original"],
    utc=True
).dt.tz_convert("Asia/Kolkata")

# Identify original order hour
refund_full_check["original_hour"] = (
    refund_full_check["original_time"].dt.hour
)

# Identify Night or Day
refund_full_check["time_period"] = (
    refund_full_check["original_hour"].apply(
        lambda hour: "Night" if 0 <= hour < 4 else "Day"
    )
)

# Keep refunds for original orders since launch
refund_launch = refund_full_check[
    refund_full_check["original_time"] >= launch_date
].copy()

# Calculate refunded GMV by period
refunded_gmv = (
    refund_launch.groupby("time_period")["gmv_refund"]
    .sum().abs()
)

# Calculate total GMV by period
total_gmv = launch_df.groupby("time_period")["gmv"].sum()

# Calculate refund percentage
refund_rate = (refunded_gmv / total_gmv) * 100

print("\n========== Q9: REFUND RATE ==========")
print("Refunded GMV:")
print(refunded_gmv.round(2))

print("\nTotal GMV:")
print(total_gmv.round(2))

print("\nRefund Rate (%):")
print(refund_rate.round(2))

# Q10: Verify duplicate rows removed

original_orders = pd.read_csv("Data/Raw/orders.csv")
cleaned_orders = pd.read_csv("Data/processed/cleaned_orders.csv")

original_rows = len(original_orders)
cleaned_rows = len(cleaned_orders)

duplicates_removed = original_rows - cleaned_rows

print("\n========== Q10: DUPLICATE ROWS REMOVED ==========")
print("Original rows:", original_rows)
print("Cleaned rows:", cleaned_rows)
print("Duplicate/test rows removed:", duplicates_removed)

# Q11: Count raw rows with UTC timestamps

raw_orders = pd.read_csv("Data/Raw/orders.csv")

utc_rows = raw_orders["created_at"].astype(str).str.endswith("Z").sum()

print("\n========== Q11: UTC TIMESTAMP ROWS ==========")
print("Total raw rows:", len(raw_orders))
print("Rows with UTC timestamps:", utc_rows)

# Q12: Inspect experiment assignment data

experiment_df = pd.read_csv("Data/Raw/experiment_assignment.csv")

print("\n========== Q12: EXPERIMENT DATA INSPECTION ==========")
print("Dataset shape:", experiment_df.shape)

print("\nColumn names:")
print(experiment_df.columns.tolist())

print("\nFirst 5 records:")
print(experiment_df.head())

print("\nExperiment group counts:")
print(experiment_df.iloc[:, -1].value_counts())

print("\nDuplicate customer IDs:")
print(experiment_df.iloc[:, 0].duplicated().sum())
print("\nExperiment group distribution:")
print(experiment_df["experiment_group"].value_counts())

print("\nExperiment group percentages:")
print(
    experiment_df["experiment_group"]
    .value_counts(normalize=True)
    .mul(100)
    .round(2)
)
# Q12: Calculate night orders per assigned customer

night_orders_by_customer = (
    launch_df[launch_df["time_period"] == "Night"]
    .groupby("customer_id")
    .size()
    .reset_index(name="night_orders")
)

# Include every assigned customer, even those with zero night orders
experiment_results = experiment_df.merge(
    night_orders_by_customer,
    on="customer_id",
    how="left"
)

experiment_results["night_orders"] = (
    experiment_results["night_orders"].fillna(0)
)

# Compare both experiment groups
experiment_summary = experiment_results.groupby(
    "experiment_group"
)["night_orders"].agg(
    assigned_users="count",
    total_night_orders="sum",
    average_orders_per_user="mean"
)

print("\n========== Q12: NIGHT ORDERS PER ASSIGNED USER ==========")
print(experiment_summary.to_string())
# Calculate percentage lift

control_avg = experiment_summary.loc[
    "control", "average_orders_per_user"
]

free_delivery_avg = experiment_summary.loc[
    "free_delivery", "average_orders_per_user"
]

percentage_lift = (
    (free_delivery_avg - control_avg) / control_avg
) * 100

print("\n========== EXPERIMENT PERCENTAGE LIFT ==========")
print("Control average:", round(control_avg, 4))
print("Free delivery average:", round(free_delivery_avg, 4))
print("Percentage lift:", round(percentage_lift, 2), "%")
# Statistical significance test

from scipy.stats import ttest_ind

control_orders = experiment_results.loc[
    experiment_results["experiment_group"] == "control",
    "night_orders"
]

free_delivery_orders = experiment_results.loc[
    experiment_results["experiment_group"] == "free_delivery",
    "night_orders"
]

test_result = ttest_ind(
    free_delivery_orders,
    control_orders,
    equal_var=False
)

print("\n========== STATISTICAL SIGNIFICANCE TEST ==========")
print("T-statistic:", round(test_result.statistic, 4))
print("P-value:", test_result.pvalue)

if test_result.pvalue < 0.05:
    print("Result: Statistically significant")
else:
    print("Result: Not statistically significant")
    import numpy as np
from scipy.stats import t

# Calculate group statistics
n1 = len(free_delivery_orders)
n2 = len(control_orders)

mean1 = free_delivery_orders.mean()
mean2 = control_orders.mean()

var1 = free_delivery_orders.var()
var2 = control_orders.var()

# Difference between group averages
mean_difference = mean1 - mean2

# Standard error
standard_error = np.sqrt(
    (var1 / n1) + (var2 / n2)
)

# Welch degrees of freedom
df_welch = (
    (var1 / n1 + var2 / n2) ** 2
    /
    (
        ((var1 / n1) ** 2 / (n1 - 1))
        +
        ((var2 / n2) ** 2 / (n2 - 1))
    )
)

# 95% confidence interval
critical_value = t.ppf(0.975, df_welch)

lower = mean_difference - critical_value * standard_error
upper = mean_difference + critical_value * standard_error

print("\n========== 95% CONFIDENCE INTERVAL ==========")
print("Average difference:", round(mean_difference, 4))
print("Lower bound:", round(lower, 4))
print("Upper bound:", round(upper, 4))
# Night order conversion rate

experiment_results["night_converted"] = (
    experiment_results["night_orders"] > 0
)

conversion_summary = experiment_results.groupby(
    "experiment_group"
)["night_converted"].agg(
    converted_customers="sum",
    total_customers="count",
    conversion_rate="mean"
)

conversion_summary["conversion_rate"] *= 100

print("\n========== NIGHT ORDER CONVERSION RATE ==========")
print(conversion_summary.round(2).to_string())
# Q12: Night order AOV by experiment group

night_experiment_orders = launch_df[
    launch_df["time_period"] == "Night"
].merge(
    experiment_df[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner"
)

aov_experiment = night_experiment_orders.groupby(
    "experiment_group"
)["gmv"].mean()

print("\n========== NIGHT AOV BY EXPERIMENT GROUP ==========")
print(aov_experiment.round(2).to_string())

# Q12: Inspect cost data

print("\n========== RIDER COST DETAILS ==========")
print(rider_cost_df.columns.tolist())
print(rider_cost_df.head().to_string())

print("\n========== NIGHT ORDER COLUMNS ==========")
print(night_experiment_orders.columns.tolist())
# Q12: Contribution Margin by Experiment Group

experiment_margin = night_experiment_orders.groupby(
    "experiment_group"
)["contribution_margin"].mean()

print("\n========== NIGHT CONTRIBUTION MARGIN BY GROUP ==========")
print(experiment_margin.round(2).to_string())
# Q12: Weekly experiment analysis

night_experiment_orders["order_week"] = (
    night_experiment_orders["created_at_ist"]
    .dt.to_period("W")
    .astype(str)
)

weekly_orders = night_experiment_orders.groupby(
    ["order_week", "experiment_group"]
).size().reset_index(name="night_orders")

weekly_users = experiment_results.copy()

weekly_users["order_week"] = "Overall"

print("\n========== WEEKLY NIGHT ORDER TREND ==========")
print(weekly_orders.to_string(index=False))
# Q12: Weekly orders per assigned customer

weekly_orders["assigned_users"] = weekly_orders[
    "experiment_group"
].map(
    experiment_summary["assigned_users"]
)

weekly_orders["orders_per_user"] = (
    weekly_orders["night_orders"]
    / weekly_orders["assigned_users"]
)

weekly_comparison = weekly_orders.pivot(
    index="order_week",
    columns="experiment_group",
    values="orders_per_user"
)

weekly_comparison["lift_percentage"] = (
    (
        weekly_comparison["free_delivery"]
        - weekly_comparison["control"]
    )
    / weekly_comparison["control"]
) * 100

print("\n========== WEEKLY EXPERIMENT LIFT ==========")
print(weekly_comparison.round(4).to_string())
first_two_weeks = weekly_comparison.iloc[:2]["lift_percentage"].mean()

last_two_weeks = weekly_comparison.iloc[-2:]["lift_percentage"].mean()

print("\n========== NOVELTY EFFECT SUMMARY ==========")
print("Average lift in first 2 weeks:", round(first_two_weeks, 2), "%")
print("Average lift in last 2 weeks:", round(last_two_weeks, 2), "%")
print(
    "Change in lift:",
    round(last_two_weeks - first_two_weeks, 2),
    "percentage points"
)
# Total night contribution margin per customer

customer_margin = (
    night_experiment_orders
    .groupby("customer_id")["contribution_margin"]
    .sum()
    .reset_index()
)

customer_margin.rename(
    columns={"contribution_margin": "total_margin"},
    inplace=True
)

# Include all assigned customers, even those with zero night orders

experiment_margin = experiment_df.merge(
    customer_margin,
    on="customer_id",
    how="left"
)

experiment_margin["total_margin"] = (
    experiment_margin["total_margin"].fillna(0)
)

print("\n========== CUSTOMER MARGIN CHECK ==========")
print("Total assigned customers:", len(experiment_margin))
print("Customers with no night orders:",
      (experiment_margin["total_margin"] == 0).sum())
customer_margin_summary = (
    experiment_margin
    .groupby("experiment_group")["total_margin"]
    .mean()
    .reset_index()
)

print("\n========== MARGIN PER ASSIGNED CUSTOMER ==========")
print(customer_margin_summary.to_string(index=False))
margin_values = customer_margin_summary.set_index(
    "experiment_group"
)["total_margin"]

control_margin = margin_values["control"]
free_delivery_margin = margin_values["free_delivery"]

difference = free_delivery_margin - control_margin

print("\n========== FINAL MARGIN COMPARISON ==========")
print("Control margin:", round(control_margin, 2))
print("Free delivery margin:", round(free_delivery_margin, 2))
print("Difference per assigned customer:", round(difference, 2))
# Randomisation check: Customer distribution by city

customer_data = pd.read_csv("Data/Raw/customers.csv")

experiment_city = experiment_df.merge(
    customer_data[["customer_id", "city"]],
    on="customer_id",
    how="left"
)

city_distribution = pd.crosstab(
    experiment_city["city"],
    experiment_city["experiment_group"],
    normalize="columns"
) * 100

print("\n========== CITY RANDOMISATION CHECK ==========")
print(city_distribution.round(2))
print("\n========== ASSIGNMENT DATE CHECK ==========")

print(
    experiment_df["assigned_at"]
    .value_counts()
    .to_string()
)

print(
    "\nMissing assignment dates:",
    experiment_df["assigned_at"].isna().sum()
)