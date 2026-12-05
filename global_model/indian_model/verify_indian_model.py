import os
import joblib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(
    BASE_DIR,
    "indian_two_crop_random_forest.pkl"
)

# Load saved models
indian_model = joblib.load(MODEL_PATH)

print("MODEL LOADED SUCCESSFULLY!")

print("\nAvailable components:")
print(indian_model.keys())

print("\nSugarcane model:")
print(type(indian_model["sugarcane_model"]))

print("\nOther crops model:")
print(type(indian_model["other_crops_model"]))

print("\nValidation metrics:")
print(indian_model["validation_metrics"])
import pandas as pd

DATASET_PATH = os.path.join(
    BASE_DIR,
    "..",
    "new_dataset",
    "crop_yield_dataset_with_provenance.csv"
)

df = pd.read_csv(DATASET_PATH)

features = indian_model["features"]

# Select one test record
sample = df[df["Year"] >= 2013][features].iloc[[0]]

# Select model based on crop
if sample.iloc[0]["Crop"] == "Sugarcane":
    selected_model = indian_model["sugarcane_model"]
else:
    selected_model = indian_model["other_crops_model"]

prediction = selected_model.predict(sample)

print("\nACTUAL CROP:", sample.iloc[0]["Crop"])
print("PREDICTED YIELD:", round(prediction[0], 2), "kg/ha")