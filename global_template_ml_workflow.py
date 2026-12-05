
# ============================================================
# STEP 2: DATA COLLECTION
# ============================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
from sklearn import metrics

from sklearn.model_selection import RandomizedSearchCV
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import os

df = pd.read_csv("global_model/global_yield_model_data.csv")

print("Original Dataset")
print(df.head())
print("\nDataset Shape:", df.shape)
print("\nColumn Names:")
print(df.columns)


# ============================================================
# STEP 3: DATA PREPROCESSING
# ============================================================

# Keep a copy of the original data.
original_df = df.copy()

# Select required columns.
df = df[
    ['Country', 'Crop', 'Year', 'Yield_tonnes_per_ha']
].copy()

# Convert numeric columns.
df['Year'] = pd.to_numeric(df['Year'], errors='coerce')
df['Yield_tonnes_per_ha'] = pd.to_numeric(
    df['Yield_tonnes_per_ha'], errors='coerce'
)

# Remove missing values.
df.dropna(
        subset=['Country', 'Crop', 'Year', 'Yield_tonnes_per_ha'],
    inplace=True
)

# Remove invalid values.
df = df[df['Yield_tonnes_per_ha'] > 0]

# Remove duplicate records.
df.drop_duplicates(inplace=True)

# Keep required columns.
df = df[
    ['Country', 'Crop', 'Year', 'Yield_tonnes_per_ha']
]

print("\nCleaned Dataset")
print(df.head())
print("\nCleaned Dataset Shape:", df.shape)
print("\nMissing Values:")
print(df.isnull().sum())

df.to_csv(
    "global_model/template_cleaned_agricultural_yield.csv",
    index=False
)

# ============================================================
# STEP 4: EXPLORATORY DATA ANALYSIS (EDA)
# ============================================================

print("\nDATASET DESCRIPTION")
print(df.describe())

print("\nCOUNTRY-WISE AVERAGE YIELD")
print(
    df.groupby('Country')['Yield_tonnes_per_ha']
    .mean()
    .sort_values(ascending=False)
)

print("\nTOP 10 CROP-WISE AVERAGE YIELD")
print(
    df.groupby('Crop')['Yield_tonnes_per_ha']
    .mean()
    .sort_values(ascending=False)
    .head(10)
)


# ============================================================
# GRAPH 1: TOP 10 CROPS BY NUMBER OF RECORDS
# ============================================================

top_crops = df['Crop'].value_counts().head(10)

plt.figure(figsize=(10, 5))
top_crops.plot(kind='bar')
plt.title("Top 10 Crops by Number of Records")
plt.xlabel("Crop")
plt.ylabel("Number of Records")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()


# ============================================================
# GRAPH 2: COUNTRY-WISE AVERAGE YIELD
# ============================================================

country_yield = (
    df.groupby('Country')['Yield_tonnes_per_ha']
    .mean()
    .sort_values(ascending=False)
)

plt.figure(figsize=(14, 6))
country_yield.plot(kind='bar')
plt.title("Average Agricultural Yield by Country")
plt.xlabel("Country")
plt.ylabel("Average Yield (tonnes/ha)")
plt.tight_layout()
plt.show()


# ============================================================
# GRAPH 3: TOP 10 CROPS BY AVERAGE YIELD
# ============================================================

crop_yield = (
    df.groupby('Crop')['Yield_tonnes_per_ha']
    .mean()
    .sort_values(ascending=False)
    .head(10)
)

plt.figure(figsize=(10, 5))
crop_yield.plot(kind='bar')
plt.title("Top 10 Crops by Average Yield")
plt.xlabel("Crop")
plt.ylabel("Average Yield (tonnes/ha)")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()


# ============================================================
# GRAPH 4: YEAR-WISE AVERAGE YIELD
# ============================================================

year_yield = df.groupby('Year')['Yield_tonnes_per_ha'].mean()

plt.figure(figsize=(12, 5))
year_yield.plot(kind='line')
plt.title("Year-wise Agricultural Yield Trend")
plt.xlabel("Year")
plt.ylabel("Average Yield (tonnes/ha)")
plt.tight_layout()
plt.show()


# ============================================================
# GRAPH 5: YIELD DISTRIBUTION
# ============================================================

plt.figure(figsize=(10, 5))
sns.histplot(df['Yield_tonnes_per_ha'], bins=50, kde=True)
plt.title("Distribution of Agricultural Yield")
plt.xlabel("Yield (tonnes/ha)")
plt.ylabel("Frequency")
plt.tight_layout()
plt.show()


# ============================================================
# GRAPH 6: YIELD BOXPLOT
# ============================================================

plt.figure(figsize=(10, 5))
sns.boxplot(x=df['Yield_tonnes_per_ha'])
plt.title("Agricultural Yield Boxplot")
plt.xlabel("Yield (tonnes/ha)")
plt.tight_layout()
plt.show()


# ============================================================
# GRAPH 7: CORRELATION HEATMAP
# ============================================================

plt.figure(figsize=(8, 5))
sns.heatmap(
    df[['Year', 'Yield_tonnes_per_ha']].corr(),
    annot=True,
    cmap='coolwarm'
)
plt.title("Correlation Heatmap")
plt.tight_layout()
plt.show()

# ============================================================
# STEP 5: FEATURE ENGINEERING
# ============================================================

# Select input features (X).
X = df[['Country', 'Crop', 'Year']]

# Select target variable (Y).
y = df['Yield_tonnes_per_ha']

print("\nFEATURES (X)")
print(X.head())

print("\nTARGET (Y)")
print(y.head())

print("\nFEATURE SHAPE:", X.shape)
print("TARGET SHAPE:", y.shape)
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor


# ============================================================
# STEP 6: MODEL SELECTION AND TRAINING
# ============================================================

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline

from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor

from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    median_absolute_error,
    r2_score
)

# ------------------------------------------------------------
# CHRONOLOGICAL DATA SPLITTING
# ------------------------------------------------------------

train_mask = df['Year'] <= 2018
validation_mask = df['Year'].between(2019, 2021)
test_mask = df['Year'].between(2022, 2024)

X_train = X.loc[train_mask]
y_train = y.loc[train_mask]

X_val = X.loc[validation_mask]
y_val = y.loc[validation_mask]

X_test = X.loc[test_mask]
y_test = y.loc[test_mask]

print("\nTRAINING DATA:", X_train.shape)
print("VALIDATION DATA:", X_val.shape)
print("TESTING DATA:", X_test.shape)

# ------------------------------------------------------------
# PREPROCESSING
# ------------------------------------------------------------

preprocessor = ColumnTransformer(
    transformers=[
        (
            'cat',
            OneHotEncoder(
                handle_unknown='ignore',
                min_frequency=2
            ),
            ['Country', 'Crop']
        ),
        (
            'num',
            StandardScaler(),
            ['Year']
        )
    ]
)

# ------------------------------------------------------------
# MODEL 1: LINEAR REGRESSION
# ------------------------------------------------------------

lr_model = Pipeline(steps=[
    ('preprocessor', preprocessor),
    ('regressor', LinearRegression())
])

lr_model.fit(X_train, y_train)

print("\nLinear Regression Training Completed!")

# ------------------------------------------------------------
# MODEL 2: DECISION TREE
# ------------------------------------------------------------

dt_model = Pipeline(steps=[
    ('preprocessor', preprocessor),
    ('regressor', DecisionTreeRegressor(
        random_state=42
    ))
])

dt_model.fit(X_train, y_train)

print("Decision Tree Training Completed!")

# ------------------------------------------------------------
# MODEL 3: RANDOM FOREST
# ------------------------------------------------------------

rf_model = Pipeline(steps=[
    ('preprocessor', preprocessor),
    ('regressor', RandomForestRegressor(
        n_estimators=100,
        max_depth=25,
        max_features=0.7,
        min_samples_leaf=2,
        min_samples_split=5,
        random_state=42,
        n_jobs=-1
    ))
])

rf_model.fit(X_train, y_train)

print("Random Forest Training Completed!")

print("\nALL MODELS TRAINED SUCCESSFULLY!")


# ============================================================
# STEP 7: MODEL EVALUATION AND PREDICTION
# ============================================================

def evaluate_model(model, X_data, y_data, model_name):

    y_pred = model.predict(X_data)

    mae = mean_absolute_error(y_data, y_pred)
    mse = mean_squared_error(y_data, y_pred)
    rmse = np.sqrt(mse)
    r2 = r2_score(y_data, y_pred)
    median_ae = median_absolute_error(y_data, y_pred)

    print("\n", model_name)
    print("--------------------------------")

    print("MAE:", mae)
    print("MSE:", mse)
    print("RMSE:", rmse)
    print("R2 Score:", r2)
    print("Median Absolute Error:", median_ae)

    return {
        'MAE': mae,
        'MSE': mse,
        'RMSE': rmse,
        'R2 Score': r2,
        'Median AE': median_ae
    }, y_pred


# ------------------------------------------------------------
# VALIDATION EVALUATION
# ------------------------------------------------------------

lr_metrics, lr_val_pred = evaluate_model(
    lr_model, X_val, y_val, "Linear Regression"
)

dt_metrics, dt_val_pred = evaluate_model(
    dt_model, X_val, y_val, "Decision Tree"
)

rf_metrics, rf_val_pred = evaluate_model(
    rf_model, X_val, y_val, "Random Forest"
)


# ============================================================
# GRAPH 8: ACTUAL VS PREDICTED VALUES
# ============================================================

plt.figure(figsize=(8, 6))

plt.scatter(
    y_val,
    rf_val_pred,
    alpha=0.3
)

plt.xlabel("Actual Yield")
plt.ylabel("Predicted Yield")
plt.title("Actual vs Predicted Yield - Random Forest")

plt.tight_layout()
plt.show()


# ============================================================
# GRAPH 9: ERROR DISTRIBUTION
# ============================================================

errors = y_val.values - rf_val_pred

plt.figure(figsize=(8, 5))

sns.histplot(
    errors,
    bins=50,
    kde=True
)

plt.title("Random Forest Prediction Error Distribution")
plt.xlabel("Prediction Error")
plt.ylabel("Frequency")

plt.tight_layout()
plt.show()


# ============================================================
# STEP 8: FEATURE IMPORTANCE
# ============================================================

rf_preprocessor = rf_model.named_steps['preprocessor']

rf_regressor = rf_model.named_steps['regressor']

feature_names = rf_preprocessor.get_feature_names_out()

importances = rf_regressor.feature_importances_

feature_importance = pd.DataFrame({
    'Feature': feature_names,
    'Importance': importances
})

feature_importance = feature_importance.sort_values(
    by='Importance',
    ascending=False
)

print("\nTOP 15 IMPORTANT FEATURES")

print(feature_importance.head(15))


# ------------------------------------------------------------
# GRAPH 10: TOP 15 FEATURE IMPORTANCE
# ------------------------------------------------------------

plt.figure(figsize=(10, 6))

sns.barplot(
    data=feature_importance.head(15),
    x='Importance',
    y='Feature'
)

plt.title("Top 15 Feature Importances - Random Forest")

plt.tight_layout()
plt.show()


# ------------------------------------------------------------
# GRAPH 11: COUNTRY, CROP AND YEAR IMPORTANCE
# ------------------------------------------------------------

country_importance = feature_importance[
    feature_importance['Feature'].str.startswith(
        'cat__Country_'
    )
]['Importance'].sum()

crop_importance = feature_importance[
    feature_importance['Feature'].str.startswith(
        'cat__Crop_'
    )
]['Importance'].sum()

year_importance = feature_importance[
    feature_importance['Feature'].str.startswith(
        'num__Year'
    )
]['Importance'].sum()

importance_summary = pd.DataFrame({
    'Feature Group': ['Country', 'Crop', 'Year'],
    'Importance': [
        country_importance,
        crop_importance,
        year_importance
    ]
})

print("\nFEATURE GROUP IMPORTANCE")
print(importance_summary)

plt.figure(figsize=(8, 5))

sns.barplot(
    data=importance_summary,
    x='Feature Group',
    y='Importance'
)

plt.title("Country, Crop and Year Importance")

plt.tight_layout()
plt.show()


# ============================================================
# STEP 9: HYPERPARAMETER TUNING
# ============================================================

# Use a chronological subset of training data.
# This reduces computational time.

tune_mask = X_train['Year'] >= 2000

X_tune = X_train.loc[tune_mask]
y_tune = y_train.loc[tune_mask]

# Create Random Forest pipeline.

tuning_model = Pipeline(steps=[
    ('preprocessor', preprocessor),
    ('regressor', RandomForestRegressor(
        random_state=42,
        n_jobs=-1
    ))
])

# Hyperparameter search space.

param_grid = {
    'regressor__n_estimators': [50, 100, 150],
    'regressor__max_depth': [15, 20, 25, None],
    'regressor__min_samples_split': [2, 5, 10],
    'regressor__min_samples_leaf': [1, 2, 4],
    'regressor__max_features': [0.5, 0.7, 1.0]
}

# Time-based cross-validation.

time_cv = TimeSeriesSplit(n_splits=3)

random_search = RandomizedSearchCV(
    estimator=tuning_model,
    param_distributions=param_grid,
    n_iter=6,
    cv=time_cv,
    scoring='r2',
    random_state=42,
    n_jobs=1,
    verbose=1
)

print("\nStarting Hyperparameter Tuning...")

random_search.fit(X_tune, y_tune)

print("\nBEST PARAMETERS:")
print(random_search.best_params_)

print("\nBEST CROSS-VALIDATION R2:")
print(random_search.best_score_)

# Train best estimator on complete training data.

tuned_model = random_search.best_estimator_

tuned_model.fit(X_train, y_train)

print("\nTUNED RANDOM FOREST TRAINING COMPLETED!")


# ============================================================
# STEP 10: VALIDATION COMPARISON AND FINAL TESTING
# ============================================================

# ------------------------------------------------------------
# VALIDATION MODEL COMPARISON
# ------------------------------------------------------------

tuned_val_metrics, tuned_val_pred = evaluate_model(
    tuned_model,
    X_val,
    y_val,
    "Tuned Random Forest"
)

validation_results = []

validation_models = {
    'Linear Regression': lr_metrics,
    'Decision Tree': dt_metrics,
    'Random Forest': rf_metrics,
    'Tuned Random Forest': tuned_val_metrics
}

for model_name, values in validation_models.items():

    validation_results.append({
        'Model': model_name,
        'MAE': values['MAE'],
        'MSE': values['MSE'],
        'RMSE': values['RMSE'],
        'R2 Score': values['R2 Score'],
        'Median AE': values['Median AE']
    })

validation_results_df = pd.DataFrame(validation_results)

print("\nVALIDATION MODEL COMPARISON")

print(
    validation_results_df.sort_values(
        by='R2 Score',
        ascending=False
    )
)


# ------------------------------------------------------------
# SELECT BEST MODEL USING VALIDATION R2
# ------------------------------------------------------------

model_objects = {
    'Linear Regression': lr_model,
    'Decision Tree': dt_model,
    'Random Forest': rf_model,
    'Tuned Random Forest': tuned_model
}

best_model_name = validation_results_df.loc[
    validation_results_df['R2 Score'].idxmax(),
    'Model'
]

final_model = model_objects[best_model_name]

print("\nSELECTED MODEL:", best_model_name)


# ------------------------------------------------------------
# GRAPH 12: VALIDATION MODEL COMPARISON
# ------------------------------------------------------------

plt.figure(figsize=(10, 6))

sns.barplot(
    data=validation_results_df,
    x='Model',
    y='R2 Score'
)

plt.title("Validation Model Performance Comparison")
plt.ylabel("R2 Score")
plt.xlabel("Machine Learning Models")

plt.xticks(rotation=15)

plt.tight_layout()
plt.show()


# ------------------------------------------------------------
# FINAL TESTING ON UNSEEN FUTURE PERIOD
# ------------------------------------------------------------

test_metrics, test_predictions = evaluate_model(
    final_model,
    X_test,
    y_test,
    "Final Selected Model - Test Data"
)


# ------------------------------------------------------------
# GRAPH 13: FINAL ACTUAL VS PREDICTED
# ------------------------------------------------------------

plt.figure(figsize=(8, 6))

plt.scatter(
    y_test,
    test_predictions,
    alpha=0.3
)

plt.xlabel("Actual Yield")
plt.ylabel("Predicted Yield")

plt.title(
    "Final Actual vs Predicted Agricultural Yield"
)

plt.tight_layout()
plt.show()


# ------------------------------------------------------------
# FINAL RESULTS TABLE
# ------------------------------------------------------------

final_results_df = pd.DataFrame([{
    'Selected Model': best_model_name,
    'MAE': test_metrics['MAE'],
    'MSE': test_metrics['MSE'],
    'RMSE': test_metrics['RMSE'],
    'R2 Score': test_metrics['R2 Score'],
    'Median AE': test_metrics['Median AE']
}])

print("\nFINAL TEST RESULTS")

print(final_results_df)


# ============================================================
# SAVE FINAL CANDIDATE MODEL AND RESULTS
# ============================================================

os.makedirs(
    "global_model/candidate_models",
    exist_ok=True
)

os.makedirs(
    "global_model/results",
    exist_ok=True
)

joblib.dump(
    final_model,
    "global_model/candidate_models/"
    "chronological_agricultural_yield_model.pkl"
)

validation_results_df.to_csv(
    "global_model/results/validation_model_comparison.csv",
    index=False
)

final_results_df.to_csv(
    "global_model/results/final_test_results.csv",
    index=False
)

print("\nCANDIDATE MODEL SAVED SUCCESSFULLY!")


# ============================================================
# SAMPLE PREDICTION FOR 2025
# ============================================================

sample_input = pd.DataFrame({
    'Country': [df['Country'].iloc[0]],
    'Crop': [df['Crop'].iloc[0]],
    'Year': [2025]
})

predicted_yield = final_model.predict(sample_input)

print("\nSAMPLE AGRICULTURAL YIELD PREDICTION")

print(sample_input)

print(
    "Predicted Yield:",
    predicted_yield[0],
    "tonnes per hectare"
)


# ============================================================
# FINAL PROJECT CONCLUSION
# ============================================================

print("\n========================================")
print("PROJECT CONCLUSION")
print("========================================")

print("Dataset Records:", len(df))

print("Countries:", df['Country'].nunique())

print("Crops:", df['Crop'].nunique())

print("Selected Model:", best_model_name)

print("Final Test R2:", test_metrics['R2 Score'])

print("Final Test MAE:", test_metrics['MAE'])

print("Final Test RMSE:", test_metrics['RMSE'])

print("\nGlobal Agricultural Yield Prediction Completed!")
