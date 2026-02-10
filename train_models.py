"""Real Estate ML Model Training Script.

This script trains machine learning models to predict:
1. Days on Market (DOM) - How long a property will stay on the market
2. Property Price - The expected sale price

The script:
- Loads and preprocesses real estate data
- Tests multiple ML algorithms
- Selects the best performing model
- Saves trained models for production use

Example:
    Run from command line:
        $ python train_models.py

Attributes:
    None

Todo:
    * Implement hyperparameter tuning
    * Add cross-validation
    * Implement time-based validation
"""

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.ensemble import (
    ExtraTreesRegressor, 
    RandomForestRegressor, 
    GradientBoostingRegressor,
    AdaBoostRegressor,
    HistGradientBoostingRegressor
)
from sklearn.linear_model import Ridge, Lasso, ElasticNet
from sklearn.tree import DecisionTreeRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib
import os
from datetime import datetime
import warnings

warnings.filterwarnings('ignore')

print("=" * 80)
print("REAL ESTATE ML MODEL TRAINING - ALGORITHM COMPARISON")
print("=" * 80)
print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

# =============================================================================
# DATA LOADING AND PREPROCESSING
# =============================================================================

print("Loading data...")
data_dir = "ml/data"
listings_file = [f for f in os.listdir(data_dir) if f.startswith("clean_sales_listings")][0]
df = pd.read_csv(os.path.join(data_dir, listings_file))

# Normalize column names to lowercase for consistency
df.columns = df.columns.str.lower()
print(f"Loaded {len(df)} records\n")

# Build training dataset
train_df = df.copy()

# Cap days_on_market at 365 days to handle outliers
# Rationale: Properties staying >365 days are outliers that can skew the model
train_df["days_on_market_capped"] = train_df["days_on_market"].clip(upper=365)

# =============================================================================
# FEATURE ENGINEERING
# =============================================================================

# Extract temporal features from listing date
# These capture seasonal and weekly patterns in real estate sales
if "listed_date" in train_df.columns:
    train_df["listed_date"] = pd.to_datetime(train_df["listed_date"], errors="coerce")
    train_df["listed_year"] = train_df["listed_date"].dt.year
    train_df["listed_month"] = train_df["listed_date"].dt.month
    train_df["listed_dayofweek"] = train_df["listed_date"].dt.dayofweek

# =============================================================================
# TARGET VARIABLES AND FEATURE SELECTION
# =============================================================================

# Define target variables
y_dom = train_df["days_on_market_capped"]  # Days on market (capped)
y_price = train_df["current_price"]  # Property price

# Drop columns to prevent data leakage and remove non-predictive features
# Data leakage prevention: Exclude any information not available at listing time
drop_cols = [
    "days_on_market",           # Raw target (use capped version)
    "days_on_market_capped",    # Target variable
    "current_price",            # Target variable for price model
    "listing_id",               # Identifier (no predictive value)
    "address",                  # Too specific (overfitting risk)
    "street",                   # Too specific (overfitting risk)
    "mls_number",               # Identifier
    "agent_id",                 # Post-listing information
    "office_id",                # Post-listing information
    "removed_date",             # Future information (data leakage)
    "last_seen_ts",             # Future information (data leakage)
    "status",                   # Post-listing information
]

X = train_df.drop(columns=[c for c in drop_cols if c in train_df.columns])

# Replace infinities with NaN for proper handling
X = X.replace([np.inf, -np.inf], np.nan)

# Remove raw date strings (temporal features already extracted)
date_cols = ["listed_date", "created_date"]
X = X.drop(columns=[c for c in date_cols if c in X.columns])

# Identify numeric and categorical columns
num_cols = X.select_dtypes(include=["int64", "float64"]).columns.tolist()
cat_cols = X.select_dtypes(include=["object", "category", "string"]).columns.tolist()

# Fill missing values
X[num_cols] = X[num_cols].fillna(X[num_cols].median())
X[cat_cols] = X[cat_cols].fillna("Unknown")

print(f"Features: {len(X.columns)} total")
print(f"  - Numeric: {len(num_cols)}")
print(f"  - Categorical: {len(cat_cols)}")
print(f"Categorical columns: {cat_cols}\n")

# Enhanced preprocessor with scaling for numeric features
preprocessor = ColumnTransformer(
    transformers=[
        ("num", StandardScaler(), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols)
    ]
)

# Train/test split
X_train, X_test, y_dom_train, y_dom_test = train_test_split(
    X, y_dom, test_size=0.2, random_state=42
)
_, _, y_price_train, y_price_test = train_test_split(
    X, y_price, test_size=0.2, random_state=42
)

print("=" * 80)
print("TRAINING DAYS ON MARKET (DOM) MODEL")
print("=" * 80)

# Define models to test (with reasonable default parameters)
models_to_test = {
    "ExtraTrees": ExtraTreesRegressor(n_estimators=200, random_state=42, n_jobs=-1),
    "RandomForest": RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1),
    "GradientBoosting": GradientBoostingRegressor(n_estimators=200, random_state=42),
    "HistGradientBoosting": HistGradientBoostingRegressor(max_iter=200, random_state=42),
    "AdaBoost": AdaBoostRegressor(n_estimators=100, random_state=42),
    "DecisionTree": DecisionTreeRegressor(random_state=42),
    "Ridge": Ridge(alpha=1.0),
    "Lasso": Lasso(alpha=1.0),
    "ElasticNet": ElasticNet(alpha=1.0, random_state=42),
    "KNeighbors": KNeighborsRegressor(n_neighbors=5, n_jobs=-1)
}

results = []

print("\nTesting algorithms (this may take a few minutes)...\n")
print(f"{'Algorithm':<25} {'MAE (days)':<15} {'RMSE (days)':<15} {'R²':<10}")
print("-" * 80)

for name, model in models_to_test.items():
    try:
        # Create pipeline
        pipeline = Pipeline(steps=[
            ("preprocessor", preprocessor),
            ("model", model)
        ])
        
        # Fit model
        pipeline.fit(X_train, y_dom_train)
        
        # Predict
        pred = pipeline.predict(X_test)
        
        # Calculate metrics
        mae = mean_absolute_error(y_dom_test, pred)
        rmse = np.sqrt(mean_squared_error(y_dom_test, pred))
        r2 = r2_score(y_dom_test, pred)
        
        results.append({
            'Algorithm': name,
            'MAE': mae,
            'RMSE': rmse,
            'R²': r2,
            'Model': pipeline
        })
        
        print(f"{name:<25} {mae:<15.2f} {rmse:<15.2f} {r2:<10.3f}")
        
    except Exception as e:
        print(f"{name:<25} FAILED: {str(e)[:40]}")

# Sort by MAE (lower is better)
results_df = pd.DataFrame(results).sort_values('MAE')

print("\n" + "=" * 80)
print("RESULTS SUMMARY - RANKED BY MAE (BEST TO WORST)")
print("=" * 80)
print(results_df[['Algorithm', 'MAE', 'RMSE', 'R²']].to_string(index=False))

# Get best model
best_result = results_df.iloc[0]
dom_model = best_result['Model']

print("\n" + "=" * 80)
print("BEST DOM MODEL")
print("=" * 80)
print(f"Algorithm: {best_result['Algorithm']}")
print(f"MAE:       {best_result['MAE']:.2f} days")
print(f"RMSE:      {best_result['RMSE']:.2f} days")
print(f"R²:        {best_result['R²']:.3f}")
print("=" * 80)

# Train PRICE model (using top 3 algorithms from DOM testing)
print("\n" + "=" * 80)
print("TRAINING PRICE MODEL")
print("=" * 80)

# Use top 3 algorithms from DOM results
top_algorithms = results_df.head(3)['Algorithm'].tolist()
print(f"\nTesting top 3 algorithms from DOM: {', '.join(top_algorithms)}\n")

price_results = []
print(f"{'Algorithm':<25} {'MAE ($)':<20} {'RMSE ($)':<20} {'R²':<10}")
print("-" * 80)

for algo_name in top_algorithms:
    # Get the model class from original dict
    model_class = type(models_to_test[algo_name])
    
    # Create new instance with same params
    if algo_name in ["ExtraTrees", "RandomForest"]:
        model = model_class(n_estimators=200, random_state=42, n_jobs=-1)
    elif algo_name == "GradientBoosting":
        model = model_class(n_estimators=200, random_state=42)
    elif algo_name == "HistGradientBoosting":
        model = model_class(max_iter=200, random_state=42)
    elif algo_name == "AdaBoost":
        model = model_class(n_estimators=100, random_state=42)
    elif algo_name == "KNeighbors":
        model = model_class(n_neighbors=5, n_jobs=-1)
    else:
        model = model_class(random_state=42) if 'random_state' in model_class().get_params() else model_class()
    
    pipeline = Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("model", model)
    ])
    
    pipeline.fit(X_train, y_price_train)
    pred = pipeline.predict(X_test)
    
    mae = mean_absolute_error(y_price_test, pred)
    rmse = np.sqrt(mean_squared_error(y_price_test, pred))
    r2 = r2_score(y_price_test, pred)
    
    price_results.append({
        'Algorithm': algo_name,
        'MAE': mae,
        'RMSE': rmse,
        'R²': r2,
        'Model': pipeline
    })
    
    print(f"{algo_name:<25} ${mae:<19,.0f} ${rmse:<19,.0f} {r2:<10.3f}")

# Get best price model
price_results_df = pd.DataFrame(price_results).sort_values('MAE')
best_price_result = price_results_df.iloc[0]
price_model = best_price_result['Model']

print("\n" + "=" * 80)
print("BEST PRICE MODEL")
print("=" * 80)
print(f"Algorithm: {best_price_result['Algorithm']}")
print(f"MAE:       ${best_price_result['MAE']:,.0f}")
print(f"RMSE:      ${best_price_result['RMSE']:,.0f}")
print(f"R²:        {best_price_result['R²']:.3f}")
print("=" * 80)

# Save models
print("\n" + "=" * 80)
print("SAVING MODELS")
print("=" * 80)
os.makedirs("models", exist_ok=True)

joblib.dump(dom_model, "models/dom_model.joblib")
joblib.dump(price_model, "models/price_model.joblib")
joblib.dump(list(X.columns), "models/feature_columns.joblib")

print("\nSaved:")
print("  - models/dom_model.joblib")
print("  - models/price_model.joblib")
print("  - models/feature_columns.joblib")

print("\n" + "=" * 80)
print("RECOMMENDATIONS FOR HYPERPARAMETER TUNING")
print("=" * 80)
print("\nBased on the results, here are the recommended algorithms to tune:\n")
print("For DOM (Days on Market):")
for i, row in results_df.head(3).iterrows():
    print(f"  {i+1}. {row['Algorithm']:<20} (MAE: {row['MAE']:.2f}, R²: {row['R²']:.3f})")

print("\nFor PRICE:")
for i, row in price_results_df.head(3).iterrows():
    print(f"  {i+1}. {row['Algorithm']:<20} (MAE: ${row['MAE']:,.0f}, R²: {row['R²']:.3f})")

print("\n" + "=" * 80)
print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)
