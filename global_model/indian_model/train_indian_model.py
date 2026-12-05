
# ============================================================
# INDIAN AGRICULTURAL YIELD PREDICTION
# TWO RANDOM FOREST MODELS
# ============================================================

import os
import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# ============================================================
# DATASET PATH
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_PATH = os.path.join(
    BASE_DIR,
    "..",
    "new_dataset",
    "crop_yield_dataset_with_provenance.csv"
)

df = pd.read_csv(DATASET_PATH)

print("Dataset loaded successfully!")
print("Dataset shape:", df.shape)

# ============================================================
# STEP 4: FEATURE SELECTION
# ============================================================

features = [
    "Year", "State", "District", "Crop", "Season",
    "Temperature", "Rainfall", "Humidity", "Soil Type",
    "pH", "Nitrogen", "Phosphorus", "Potassium", "Pesticide"
]

target = "Yield"

numerical_features = [
    "Year", "Temperature", "Rainfall", "Humidity", "pH",
    "Nitrogen", "Phosphorus", "Potassium", "Pesticide"
]

categorical_features = [
    "State", "District", "Crop", "Season", "Soil Type"
]

# ============================================================
# STEP 5: CHRONOLOGICAL DATA SPLITTING
# ============================================================

train_df = df[df["Year"] <= 2008].copy()

val_df = df[
    (df["Year"] >= 2009) & (df["Year"] <= 2012)
].copy()

test_df = df[df["Year"] >= 2013].copy()

X_train = train_df[features]
y_train = train_df[target]

X_val = val_df[features]
y_val = val_df[target]

X_test = test_df[features]
y_test = test_df[target]

print("\nCHRONOLOGICAL DATA SPLIT")
print("------------------------")
print("Training records:", len(X_train))
print("Validation records:", len(X_val))
print("Test records:", len(X_test))

# ============================================================
# STEP 6: PREPARE TWO MODEL DATASETS
# ============================================================

# Sugarcane training data
X_train_sugarcane = X_train[
    X_train["Crop"] == "Sugarcane"
].copy()

y_train_sugarcane = y_train.loc[
    X_train_sugarcane.index
]

# Other crops training data
X_train_other = X_train[
    X_train["Crop"] != "Sugarcane"
].copy()

y_train_other = y_train.loc[
    X_train_other.index
]

print("\nTWO MODEL DATASETS")
print("------------------")

print("Sugarcane training records:", len(X_train_sugarcane))
print("Other crops training records:", len(X_train_other))

print("Sugarcane validation records:",
      (X_val["Crop"] == "Sugarcane").sum())

print("Other crops validation records:",
      (X_val["Crop"] != "Sugarcane").sum())

# ============================================================
# STEP 7: CREATE RANDOM FOREST PIPELINES
# ============================================================

def create_model():

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "num",
                StandardScaler(),
                numerical_features
            ),
            (
                "cat",
                OneHotEncoder(
                    handle_unknown="ignore",
                    sparse_output=False
                ),
                categorical_features
            )
        ]
    )

    model = Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("model", RandomForestRegressor(
            n_estimators=100,
            random_state=42,
            n_jobs=-1
        ))
    ])

    return model

# Create two independent models
rf_sugarcane = create_model()
rf_other = create_model()

print("\nTWO RANDOM FOREST MODELS CREATED!")
print("Sugarcane model: 100 trees")
print("Other crops model: 100 trees")

# ============================================================
# STEP 7: TRAIN BOTH RANDOM FOREST MODELS
# ============================================================

print("\nTraining Sugarcane Random Forest...")
rf_sugarcane.fit(X_train_sugarcane, y_train_sugarcane)

print("\nTraining Other Crops Random Forest...")
rf_other.fit(X_train_other, y_train_other)

print("\nBOTH MODELS TRAINED SUCCESSFULLY!")
# ============================================================
# STEP 8: VALIDATION PERFORMANCE
# ============================================================

X_val_sugarcane = X_val[X_val["Crop"] == "Sugarcane"]
X_val_other = X_val[X_val["Crop"] != "Sugarcane"]

sugar_predictions = rf_sugarcane.predict(X_val_sugarcane)
other_predictions = rf_other.predict(X_val_other)

y_val_pred = np.empty(len(X_val))

sugar_mask = X_val["Crop"].eq("Sugarcane").to_numpy()
other_mask = ~sugar_mask

y_val_pred[sugar_mask] = sugar_predictions
y_val_pred[other_mask] = other_predictions

val_mae = mean_absolute_error(y_val, y_val_pred)
val_rmse = np.sqrt(mean_squared_error(y_val, y_val_pred))
val_r2 = r2_score(y_val, y_val_pred)

print("\nVALIDATION PERFORMANCE")
print("----------------------")
print("MAE:", val_mae)
print("RMSE:", val_rmse)
print("R2 Score:", val_r2)



# ============================================================
# STEP 9: TEST PERFORMANCE
# ============================================================

X_test_sugarcane = X_test[
    X_test["Crop"] == "Sugarcane"
].copy()

X_test_other = X_test[
    X_test["Crop"] != "Sugarcane"
].copy()

y_test_sugarcane = y_test.loc[X_test_sugarcane.index]
y_test_other = y_test.loc[X_test_other.index]

# Generate predictions using the two trained models
sugar_test_predictions = rf_sugarcane.predict(X_test_sugarcane)
other_test_predictions = rf_other.predict(X_test_other)

# Combine predictions in the original test-data order
y_test_pred = np.empty(len(X_test))

sugar_test_mask = X_test["Crop"].eq("Sugarcane").to_numpy()
other_test_mask = ~sugar_test_mask

y_test_pred[sugar_test_mask] = sugar_test_predictions
y_test_pred[other_test_mask] = other_test_predictions


def calculate_metrics(actual, predicted):

    return {
        "MAE": float(mean_absolute_error(actual, predicted)),
        "RMSE": float(np.sqrt(mean_squared_error(actual, predicted))),
        "R2": float(r2_score(actual, predicted)),
        "Records": int(len(actual))
    }


test_metrics = {
    "overall": calculate_metrics(y_test, y_test_pred),
    "sugarcane": calculate_metrics(
        y_test_sugarcane,
        sugar_test_predictions
    ),
    "other_crops": calculate_metrics(
        y_test_other,
        other_test_predictions
    )
}

print("\nTEST PERFORMANCE")
print("----------------")

for model_name, metrics in test_metrics.items():

    print(f"\n{model_name.upper()}")

    print("Records:", metrics["Records"])
    print("MAE:", metrics["MAE"])
    print("RMSE:", metrics["RMSE"])
    print("R2 Score:", metrics["R2"])

# ============================================================
# STEP 9: SAVE BOTH TRAINED MODELS
# ============================================================

indian_model = {
    "sugarcane_model": rf_sugarcane,
    "other_crops_model": rf_other,
    "sugarcane_crop": "Sugarcane",
    "features": features,
    "target": target,
    "unit": "kg/ha",
    "validation_metrics": {
    "MAE": float(val_mae),
    "RMSE": float(val_rmse),
    "R2": float(val_r2)
},

"test_metrics": test_metrics
}

MODEL_PATH = os.path.join(
    BASE_DIR,
    "indian_two_crop_random_forest.pkl"
)

joblib.dump(indian_model, MODEL_PATH)

print("\nMODELS SAVED SUCCESSFULLY!")
print("Saved location:", MODEL_PATH)