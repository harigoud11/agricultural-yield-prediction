
import joblib
import pandas as pd
import shap

from decision_tree_backend.database import get_db_connection

MODEL_PATH = "global_model/indian_model/indian_two_crop_random_forest.pkl"

print("LOADING MODEL...")
models = joblib.load(MODEL_PATH)

pipeline = models["other_crops_model"]

print("LOADING DATA FROM MYSQL...")

connection = get_db_connection()

query = """
SELECT
    Year,
    State,
    District,
    Crop,
    Season,
    Temperature,
    Rainfall,
    Humidity,
    `Soil Type`,
    pH,
    Nitrogen,
    Phosphorus,
    Potassium,
    Pesticide
FROM agricultural_records
WHERE Crop != %s
ORDER BY RAND()
LIMIT 300
"""

df = pd.read_sql(
    query,
    connection,
    params=(models["sugarcane_crop"],)
)

connection.close()

print("Sample shape:", df.shape)

features = list(pipeline.feature_names_in_)
X = df[features].copy()

print("\nTRANSFORMING INPUT DATA...")

preprocessor = pipeline.named_steps["preprocessor"]
forest = pipeline.named_steps["model"]

X_transformed = preprocessor.transform(X)

feature_names = preprocessor.get_feature_names_out()

print("Transformed shape:", X_transformed.shape)

print("\nCALCULATING SHAP VALUES...")

explainer = shap.TreeExplainer(forest)

shap_values = explainer.shap_values(X_transformed)

if isinstance(shap_values, list):
    shap_values = shap_values[0]

print("SHAP shape:", shap_values.shape)

print("\nGROUPING TRANSFORMED FEATURES...")

original_features = {
    "Year": "Year",
    "State": "State",
    "District": "District",
    "Crop": "Crop",
    "Season": "Season",
    "Temperature": "Temperature",
    "Rainfall": "Rainfall",
    "Humidity": "Humidity",
    "Soil Type": "Soil Type",
    "pH": "pH",
    "Nitrogen": "Nitrogen",
    "Phosphorus": "Phosphorus",
    "Potassium": "Potassium",
    "Pesticide": "Pesticide"
}

grouped_importance = {}

for feature in original_features:

    matching_indices = [
        i for i, transformed_name in enumerate(feature_names)
        if transformed_name == f"num__{feature}"
        or transformed_name.startswith(f"cat__{feature}_")
    ]

    if matching_indices:
        grouped_importance[feature] = (
            abs(shap_values[:, matching_indices]).sum(axis=1).mean()
        )

importance_df = pd.DataFrame(
    list(grouped_importance.items()),
    columns=["Feature", "Mean_Absolute_SHAP"]
).sort_values(
    "Mean_Absolute_SHAP",
    ascending=False
)

print("\nORIGINAL FEATURE IMPORTANCE")
print("-" * 45)
print(importance_df.to_string(index=False))

importance_df.to_csv(
    "other_crops_shap_importance.csv",
    index=False
)

print("\nRESULT SAVED:")
print("other_crops_shap_importance.csv")

print("\nSHAP ANALYSIS COMPLETED")
