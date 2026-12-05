
from pathlib import Path
import numpy as np
import joblib
import pandas as pd

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


# ==========================================
# 1. PROJECT PATHS AND DATABASE CONNECTION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "global_model" / "indian_model" / "indian_two_crop_random_forest_small_candidate.pkl"

try:
    from .database import get_db_connection
except ImportError:
    from database import get_db_connection




try:
    from .forecasting import (
        get_forecast_filters,
        get_forecast_summary,
        get_yield_forecast
    )
except ImportError:
    from forecasting import (
        get_forecast_filters,
        get_forecast_summary,
        get_yield_forecast
    )



# ==========================================
# 2. LOAD EXISTING RANDOM FOREST MODELS
# ==========================================

if not MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Random Forest model not found: {MODEL_PATH}"
    )

saved_models = joblib.load(MODEL_PATH)

sugarcane_model = saved_models["sugarcane_model"]
other_crops_model = saved_models["other_crops_model"]

MODEL_FEATURES = saved_models["features"]
SUGARCANE_CROP = saved_models["sugarcane_crop"]

print("Random Forest models loaded successfully!")
print("Sugarcane model:", type(sugarcane_model).__name__)
print("Other crops model:", type(other_crops_model).__name__)
print("Model features:", MODEL_FEATURES)


# ==========================================
# 3. NUMERICAL FEATURES
# ==========================================

NUMERICAL_FEATURES = [
    "Temperature",
    "Rainfall",
    "Humidity",
    "pH",
    "Nitrogen",
    "Phosphorus",
    "Potassium",
    "Pesticide"
]


# ==========================================
# 4. LOAD AGRICULTURAL DATA FROM MYSQL
# ==========================================

# ==========================================
# 4. LOAD OPTIMIZED AGRICULTURAL DATA
# ==========================================

def load_agricultural_data():

    connection = get_db_connection()

    try:
        query = """
            SELECT
                Year,
                State,
                District,
                Crop,
                Season,
                `Soil Type`,
                Yield,
                Temperature,
                Rainfall,
                Humidity,
                pH,
                Nitrogen,
                Phosphorus,
                Potassium,
                Fertilizer,
                Pesticide
            FROM agricultural_records
        """

        data = pd.read_sql(query, connection)

        # Reduce memory used by numerical columns
        integer_columns = ["Year"]

        numerical_columns = [
            "Yield",
            "Temperature",
            "Rainfall",
            "Humidity",
            "pH",
            "Nitrogen",
            "Phosphorus",
            "Potassium",
            "Fertilizer",
            "Pesticide"
        ]

        for column in integer_columns:
            data[column] = pd.to_numeric(
                data[column],
                errors="coerce",
                downcast="integer"
            )

        for column in numerical_columns:
            data[column] = pd.to_numeric(
                data[column],
                errors="coerce",
                downcast="float"
            )

        # Store repeated text values efficiently
        categorical_columns = [
            "State",
            "District",
            "Crop",
            "Season",
            "Soil Type"
        ]

        for column in categorical_columns:
            data[column] = data[column].astype("category")

        return data

    finally:
        connection.close()


def load_availability_data():

    connection = get_db_connection()

    try:
        query = """
            SELECT
                State,
                District,
                Crop,
                Records,
                Available_Seasons,
                Available_Season,
                Data_Quality
            FROM district_crop_availability
        """

        data = pd.read_sql(query, connection)

        for column in [
            "State",
            "District",
            "Crop",
            "Available_Seasons",
            "Available_Season",
            "Data_Quality"
        ]:
            data[column] = data[column].astype("category")

        return data

    finally:
        connection.close()


# Load datasets

feature_data = load_agricultural_data()

availability_data = load_availability_data()

# Reuse the same DataFrame instead of creating another copy
indian_data = feature_data

print("Optimized agricultural data loaded!")
print("Agricultural records:", len(feature_data))
print("Availability records:", len(availability_data))

print(
    "Agricultural DataFrame memory (MB):",
    round(
        feature_data.memory_usage(deep=True).sum() / (1024 ** 2),
        2
    )
)

print(
    "Availability DataFrame memory (MB):",
    round(
        availability_data.memory_usage(deep=True).sum() / (1024 ** 2),
        2
    )
)

# ==========================================
# 5. BUILD DROPDOWN OPTIONS
# ==========================================

INDIAN_OPTIONS = {

    "states": sorted(
        indian_data["State"]
        .dropna()
        .unique()
        .tolist()
    ),

    "districts": {
        state: sorted(
            group["District"]
            .dropna()
            .unique()
            .tolist()
        )
        for state, group in indian_data.groupby("State")
    },

    "crops": sorted(
        indian_data["Crop"]
        .dropna()
        .unique()
        .tolist()
    ),

    "seasons": sorted(
        indian_data["Season"]
        .dropna()
        .unique()
        .tolist()
    ),

    "soil_types": sorted(
        indian_data["Soil Type"]
        .dropna()
        .unique()
        .tolist()
    ),

    "soil_types_by_district": {
        state: {
            district: sorted(
                district_group["Soil Type"]
                .dropna()
                .unique()
                .tolist()
            )
            for district, district_group in
            state_group.groupby("District")
        }
        for state, state_group in
        indian_data.groupby("State")
    }
}

print("Dropdown options generated successfully!")
print("Total states:", len(INDIAN_OPTIONS["states"]))
print("Total crops:", len(INDIAN_OPTIONS["crops"]))


# ==========================================
# 6. CATEGORY MATCHING
# ==========================================

def match_category(user_value: str, valid_values: list):

    normalized_value = user_value.strip().casefold()

    for valid_value in valid_values:

        if str(valid_value).strip().casefold() == normalized_value:
            return valid_value

    return None


# ==========================================
# 7. AUTOMATIC HISTORICAL FEATURE ESTIMATION
# ==========================================

def estimate_missing_features(
    state,
    district,
    crop,
    season,
    provided_features
):

    # Identify numerical values not supplied by the farmer

    missing_features = [
        column
        for column in NUMERICAL_FEATURES
        if provided_features.get(column) is None
    ]

    estimated_features = {}
    auto_filled_features = {}

    # If the farmer supplied every numerical value,
    # no historical estimation is required.

    if not missing_features:

        return (
            provided_features.copy(),
            {},
            "All numerical inputs provided by farmer"
        )

    # First preference:
    # Same state + district + crop + season

    historical_data = feature_data[
        (feature_data["State"] == state) &
        (feature_data["District"] == district) &
        (feature_data["Crop"] == crop) &
        (feature_data["Season"] == season)
    ]

    fallback_level = (
        "State + District + Crop + Season"
    )

    # Second preference:
    # Same crop + season

    if historical_data.empty:

        historical_data = feature_data[
            (feature_data["Crop"] == crop) &
            (feature_data["Season"] == season)
        ]

        fallback_level = "Crop + Season"

    # Third preference:
    # Same crop

    if historical_data.empty:

        historical_data = feature_data[
            feature_data["Crop"] == crop
        ]

        fallback_level = "Crop"

    # Final preference:
    # Overall historical dataset

    if historical_data.empty:

        historical_data = feature_data

        fallback_level = "Overall historical dataset"

    # Fill each numerical feature separately

    for column in NUMERICAL_FEATURES:

        farmer_value = provided_features.get(column)

        # Use the farmer's value whenever supplied

        if farmer_value is not None:

            estimated_features[column] = farmer_value

        else:

            median_value = pd.to_numeric(
                historical_data[column],
                errors="coerce"
            ).median()

            if pd.isna(median_value):

                raise ValueError(
                    f"Historical value unavailable for {column}"
                )

            estimated_value = float(median_value)

            estimated_features[column] = estimated_value

            auto_filled_features[column] = round(
                estimated_value,
                2
            )

    return (
        estimated_features,
        auto_filled_features,
        fallback_level
    )


# ==========================================
# 8. CREATE FASTAPI APPLICATION
# ==========================================

app = FastAPI(

    title=(
        "AGRICULTURAL YIELD PREDICTION "
        "& PRODUCTIVITY FACTOR ANALYSIS"
    ),

    description=(
        "Agricultural Intelligence Platform "
        "using MySQL and Machine Learning."
    ),

    version="4.0.0"
)


# ==========================================
# 9. CORS CONFIGURATION
# ==========================================

app.add_middleware(

    CORSMiddleware,

    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500"
    ],

    allow_credentials=False,

    allow_methods=["*"],

    allow_headers=["*"]
)


# ==========================================
# 10. PREDICTION REQUEST MODEL
# ==========================================

class PredictionInput(BaseModel):

    # Required basic information

    Year: int = Field(
        ge=1966,
        le=2017
    )

    State: str = Field(
        min_length=1
    )

    District: str = Field(
        min_length=1
    )

    Crop: str = Field(
        min_length=1
    )

    Season: str = Field(
        min_length=1
    )

    soil_type: str = Field(
        alias="Soil Type",
        min_length=1
    )

    # Optional numerical information
    # The farmer can leave these fields empty.

    Temperature: float | None = Field(
        default=None,
        ge=-2.84,
        le=29.12
    )

    Rainfall: float | None = Field(
        default=None,
        ge=7,
        le=8409
    )

    Humidity: float | None = Field(
        default=None,
        ge=24.6,
        le=83.4
    )

    pH: float | None = Field(
        default=None,
        ge=5.6,
        le=8
    )

    Nitrogen: float | None = Field(
        default=None,
        ge=0,
        le=470.97
    )

    Phosphorus: float | None = Field(
        default=None,
        ge=0,
        le=251.16
    )

    Potassium: float | None = Field(
        default=None,
        ge=0,
        le=222.54
    )

    Pesticide: float | None = Field(
        default=None,
        ge=0.09,
        le=0.44
    )


# ==========================================
# 11. HOME ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {

        "project": (
            "AGRICULTURAL YIELD PREDICTION "
            "& PRODUCTIVITY FACTOR ANALYSIS"
        ),

        "subtitle": "AGRICULTURAL INTELLIGENCE PLATFORM",

        "status": "API is running",

        "database": "MySQL",

        "model": "Indian Two-Model Random Forest",

        "documentation": "/docs"
    }


# ==========================================
# 12. HEALTH CHECK
# ==========================================

@app.get("/health")
def health():

    models_loaded = (
        sugarcane_model is not None
        and other_crops_model is not None
    )

    return {

        "status": (
            "healthy"
            if models_loaded
            else "unhealthy"
        ),

        "project": (
            "AGRICULTURAL YIELD PREDICTION "
            "& PRODUCTIVITY FACTOR ANALYSIS"
        ),

        "model_loaded": models_loaded,

        "database": "MySQL",

        "available_models": [
            "Sugarcane Random Forest",
            "Other Crops Random Forest"
        ]
    }


# ==========================================
# 12A. ECONOMIST: MODEL PERFORMANCE
# ==========================================

def make_json_safe(value):

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            make_json_safe(item)
            for item in value
        ]

    if isinstance(value, np.ndarray):
        return make_json_safe(value.tolist())

    if isinstance(value, np.generic):
        return value.item()

    if isinstance(value, pd.DataFrame):
        return make_json_safe(
            value.to_dict(orient="records")
        )

    if isinstance(value, pd.Series):
        return make_json_safe(
            value.to_dict()
        )

    return value


@app.get("/model-performance")
def get_model_performance():

    try:

        validation_metrics = saved_models[
            "validation_metrics"
        ]

        test_metrics = saved_models[
            "test_metrics"
        ]

        return {

            "success": True,

            "model_name": "Two Random Forest Models",

            "models": [
                "Sugarcane Random Forest",
                "Other Crops Random Forest"
            ],

            "target": saved_models["target"],

            "unit": saved_models["unit"],

            "features": make_json_safe(
                saved_models["features"]
            ),

            "validation_metrics": make_json_safe(
                validation_metrics
            ),

            "test_metrics": make_json_safe(
                test_metrics
            )

        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Unable to load model performance: {str(error)}"
        )

# ==========================================
# 13. INDIAN DROPDOWN OPTIONS
# ==========================================

@app.get("/indian-options")
def get_indian_options():

    return INDIAN_OPTIONS


@app.get("/factor-analysis/options")
def get_factor_analysis_options(
    state: str,
    district: str | None = None
):
    try:
        # Validate selected state
        matched_state = match_category(
            state,
            INDIAN_OPTIONS["states"]
        )

        if matched_state is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid state selected."
            )

        # Filter records by state
        filtered_data = indian_data[
            indian_data["State"] == matched_state
        ]

        # Further filter by district, if selected
        if district:
            valid_districts = (
                INDIAN_OPTIONS["districts"].get(
                    matched_state, []
                )
            )

            matched_district = match_category(
                district,
                valid_districts
            )

            if matched_district is None:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid district selected."
                )

            filtered_data = filtered_data[
                filtered_data["District"] == matched_district
            ]

        return {
            "state": matched_state,
            "district": district or "All Districts",
            "crops": sorted(
                filtered_data["Crop"]
                .dropna()
                .unique()
                .tolist()
            ),
            "seasons": sorted(
                filtered_data["Season"]
                .dropna()
                .unique()
                .tolist()
            )
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

# ==========================================
# 14. AGRICULTURAL YIELD PREDICTION
# ==========================================

@app.post("/predict")
def predict_yield(data: PredictionInput):

    try:

        # ----------------------------------
        # STEP 1: VALIDATE STATE
        # ----------------------------------

        state = match_category(
            data.State,
            INDIAN_OPTIONS["states"]
        )

        if state is None:

            raise HTTPException(
                status_code=400,
                detail="Invalid State selected."
            )

        # ----------------------------------
        # STEP 2: VALIDATE DISTRICT
        # ----------------------------------

        valid_districts = (
            INDIAN_OPTIONS["districts"].get(state, [])
        )

        district = match_category(
            data.District,
            valid_districts
        )

        if district is None:

            raise HTTPException(
                status_code=400,
                detail="Invalid District for selected State."
            )

        # ----------------------------------
        # STEP 3: VALIDATE CROP
        # ----------------------------------

        crop = match_category(
            data.Crop,
            INDIAN_OPTIONS["crops"]
        )

        if crop is None:

            raise HTTPException(
                status_code=400,
                detail="Invalid Crop selected."
            )

        # ----------------------------------
        # STEP 4: VALIDATE SEASON
        # ----------------------------------

        season = match_category(
            data.Season,
            INDIAN_OPTIONS["seasons"]
        )

        if season is None:

            raise HTTPException(
                status_code=400,
                detail="Invalid Season selected."
            )

        # ----------------------------------
        # STEP 5: VALIDATE SOIL TYPE
        # ----------------------------------

        valid_soil_types = (
            INDIAN_OPTIONS["soil_types_by_district"]
            .get(state, {})
            .get(district, [])
        )

        soil_type = match_category(
            data.soil_type,
            valid_soil_types
        )

        if soil_type is None:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid Soil Type for selected District."
                )
            )

        # ----------------------------------
        # STEP 6: COLLECT FARMER INPUTS
        # ----------------------------------

        provided_features = {

            "Temperature": data.Temperature,

            "Rainfall": data.Rainfall,

            "Humidity": data.Humidity,

            "pH": data.pH,

            "Nitrogen": data.Nitrogen,

            "Phosphorus": data.Phosphorus,

            "Potassium": data.Potassium,

            "Pesticide": data.Pesticide
        }

        # ----------------------------------
        # STEP 7: AUTO-FILL MISSING VALUES
        # ----------------------------------

        (
            estimated_features,
            auto_filled_features,
            fallback_level
        ) = estimate_missing_features(

            state,

            district,

            crop,

            season,

            provided_features
        )

        # ----------------------------------
        # STEP 8: PREPARE MODEL INPUT
        # ----------------------------------

        input_values = {

            "Year": data.Year,

            "State": state,

            "District": district,

            "Crop": crop,

            "Season": season,

            "Temperature": estimated_features["Temperature"],

            "Rainfall": estimated_features["Rainfall"],

            "Humidity": estimated_features["Humidity"],

            "Soil Type": soil_type,

            "pH": estimated_features["pH"],

            "Nitrogen": estimated_features["Nitrogen"],

            "Phosphorus": estimated_features["Phosphorus"],

            "Potassium": estimated_features["Potassium"],

            "Pesticide": estimated_features["Pesticide"]
        }

        # Check that all model features are available

        missing_model_columns = [
            column
            for column in MODEL_FEATURES
            if column not in input_values
        ]

        if missing_model_columns:

            raise ValueError(
                "Missing model features: "
                + ", ".join(missing_model_columns)
            )

        input_data = pd.DataFrame(
            [input_values],
            columns=MODEL_FEATURES
        )

        # ----------------------------------
        # STEP 9: SELECT RANDOM FOREST MODEL
        # ----------------------------------

        if crop.casefold() == str(SUGARCANE_CROP).casefold():

            selected_model = sugarcane_model

            model_name = "Sugarcane Random Forest"

        else:

            selected_model = other_crops_model

            model_name = "Other Crops Random Forest"

        # ----------------------------------
        # STEP 10: GENERATE PREDICTION
        # ----------------------------------

        prediction = float(
            selected_model.predict(input_data)[0]
        )

        if not pd.notna(prediction):

            raise ValueError(
                "Model returned an invalid prediction."
            )

        # ----------------------------------
        # STEP 11: RETURN PREDICTION
        # ----------------------------------

        return {

            "success": True,

            "state": state,

            "district": district,

            "crop": crop,

            "season": season,

            "year": data.Year,

            "predicted_yield_kg_per_hectare": round(
                prediction,
                2
            ),

            "unit": "kg/ha",

            "model_used": model_name,

            "input_features": input_values,

            "auto_filled_features": auto_filled_features,

            "farmer_provided_features": [
                column
                for column in NUMERICAL_FEATURES
                if provided_features.get(column) is not None
            ],

            "default_source": fallback_level,

            "auto_fill_count": len(auto_filled_features)
        }

    except HTTPException:

        raise

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=f"Prediction failed: {str(error)}"
        )


# ==========================================
# 15. ANALYTICS: OVERVIEW
# ==========================================


@app.get("/analytics/overview")
def analytics_overview():

    try:
        return {
            "total_records": int(len(indian_data)),

            "total_states": int(
                indian_data["State"].nunique()
            ),

            "total_districts": int(
                indian_data["District"].nunique()
            ),

            "total_crops": int(
                indian_data["Crop"].nunique()
            ),

            "total_seasons": int(
                indian_data["Season"].nunique()
            ),

            "starting_year": int(
                indian_data["Year"].min()
            ),

            "latest_year": int(
                indian_data["Year"].max()
            )
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# 16. ANALYTICS: CROP PERFORMANCE
# ==========================================

@app.get("/analytics/crop-performance")
def crop_performance():

    try:

        crop_stats = (

            indian_data.groupby("Crop")["Yield"]

            .agg(
                records="count",
                average_yield="mean",
                minimum_yield="min",
                maximum_yield="max"
            )

            .reset_index()
        )

        crop_stats = crop_stats.round(2)

        return {

            "crop_performance": crop_stats.to_dict(
                orient="records"
            )
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# 17. ANALYTICS: STATE PERFORMANCE
# ==========================================

@app.get("/analytics/state-performance")
def state_performance(crop: str = None):

    try:

        analysis_data = indian_data.copy()

        if crop:

            analysis_data = analysis_data[
                analysis_data["Crop"].str.casefold()
                == crop.casefold()
            ]

        state_stats = (

            analysis_data.groupby("State")

            .agg(

                records=("Yield", "count"),

                average_yield=("Yield", "mean"),

                minimum_yield=("Yield", "min"),

                maximum_yield=("Yield", "max"),

                total_crops=("Crop", "nunique")
            )

            .reset_index()
        )

        state_stats = state_stats.round(2)

        return {

            "selected_crop": (
                crop if crop else "All Crops"
            ),

            "state_performance": state_stats.to_dict(
                orient="records"
            )
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# 18. FARMER: DISTRICT CROP AVAILABILITY
# ==========================================

@app.get("/farmer/crop-availability")
def get_crop_availability(
    state: str,
    district: str
):

    matched_state = match_category(

        state,

        availability_data["State"]
        .dropna()
        .unique()
        .tolist()
    )

    if matched_state is None:

        raise HTTPException(
            status_code=404,
            detail="State not found in crop availability database."
        )

    state_data = availability_data[
        availability_data["State"] == matched_state
    ]

    matched_district = match_category(

        district,

        state_data["District"]
        .dropna()
        .unique()
        .tolist()
    )

    if matched_district is None:

        raise HTTPException(
            status_code=404,
            detail="District not found in crop availability database."
        )

    result = state_data[
        state_data["District"] == matched_district
    ]

    return {

        "state": matched_state,

        "district": matched_district,

        "total_crops": len(result),

        "crops": result[
            [
                "Crop",
                "Records",
                "Available_Seasons",
                "Data_Quality"
            ]
        ].to_dict(orient="records")
    }



# ==========================================
# 19. ANALYTICS: PRODUCTIVITY FACTOR ANALYSIS
# REGIONAL PERMUTATION IMPORTANCE
# ==========================================

@app.get("/analytics/productivity-factor-analysis")
def productivity_factor_analysis(
    state: str,
    district: str = None,
    crop: str = None,
    season: str = None
):

    try:

        from sklearn.inspection import permutation_importance

        # STEP 1: VALIDATE STATE

        matched_state = match_category(
            state,
            INDIAN_OPTIONS["states"]
        )

        if matched_state is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid state selected."
            )

        # STEP 2: VALIDATE DISTRICT

        matched_district = None

        if district:

            valid_districts = INDIAN_OPTIONS["districts"].get(
                matched_state, []
            )

            matched_district = match_category(
                district,
                valid_districts
            )

            if matched_district is None:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid district for selected state."
                )

        # STEP 3: VALIDATE CROP

        matched_crop = None

        if crop:

            matched_crop = match_category(
                crop,
                INDIAN_OPTIONS["crops"]
            )

            if matched_crop is None:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid crop selected."
                )

        # STEP 4: VALIDATE SEASON

        matched_season = None

        if season:

            matched_season = match_category(
                season,
                INDIAN_OPTIONS["seasons"]
            )

            if matched_season is None:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid season selected."
                )

        # STEP 5: FILTER HISTORICAL DATA

        analysis_data = feature_data[
            feature_data["State"] == matched_state
        ].copy()

        if matched_district:
            analysis_data = analysis_data[
                analysis_data["District"] == matched_district
            ]

        if matched_crop:
            analysis_data = analysis_data[
                analysis_data["Crop"] == matched_crop
            ]

        if matched_season:
            analysis_data = analysis_data[
                analysis_data["Season"] == matched_season
            ]

        analysis_data = analysis_data.dropna(
            subset=MODEL_FEATURES + ["Yield"]
        )

        total_records = len(analysis_data)

        if total_records == 0:
            raise HTTPException(
                status_code=404,
                detail="No historical records found for these filters."
            )

        # STEP 6: SELECT THE CORRECT MODEL

        if matched_crop:

            if matched_crop.casefold() == str(
                SUGARCANE_CROP
            ).casefold():

                model_groups = [
                    ("Sugarcane Random Forest", sugarcane_model)
                ]

            else:

                model_groups = [
                    ("Other Crops Random Forest", other_crops_model)
                ]

        else:

            model_groups = [
                ("Sugarcane Random Forest", sugarcane_model),
                ("Other Crops Random Forest", other_crops_model)
            ]

        # STEP 7: CALCULATE PERMUTATION IMPORTANCE

        importance_results = []
        model_sample_counts = {}

        for model_name, pipeline in model_groups:

            if model_name == "Sugarcane Random Forest":

                model_data = analysis_data[
                    analysis_data["Crop"].str.casefold()
                    == str(SUGARCANE_CROP).casefold()
                ].copy()

            else:

                model_data = analysis_data[
                    analysis_data["Crop"].str.casefold()
                    != str(SUGARCANE_CROP).casefold()
                ].copy()

            if model_data.empty:
                continue

            # Limit the analysis to 50 records per model

            sample = model_data.sample(
                n=min(50, len(model_data)),
                random_state=42
            )

            X_sample = sample[MODEL_FEATURES]
            y_sample = sample["Yield"]

            result = permutation_importance(
                pipeline,
                X_sample,
                y_sample,
                scoring="neg_mean_absolute_error",
                n_repeats=3,
                random_state=42,
                n_jobs=1
            )

            importance_results.append({
                "model": model_name,
                "count": len(sample),
                "importance": result.importances_mean,
                "std": result.importances_std
            })

            model_sample_counts[model_name] = len(sample)

        if not importance_results:

            raise HTTPException(
                status_code=404,
                detail="No records available for factor analysis."
            )

        # STEP 8: COMBINE MODEL RESULTS

        total_analyzed = sum(
            item["count"] for item in importance_results
        )

        feature_results = []

        for index, feature in enumerate(MODEL_FEATURES):

            weighted_importance = sum(
                item["importance"][index] * item["count"]
                for item in importance_results
            ) / total_analyzed

            weighted_std = sum(
                item["std"][index] * item["count"]
                for item in importance_results
            ) / total_analyzed

            feature_results.append({

                "feature": feature,

                "permutation_importance": round(
                    float(weighted_importance), 4
                ),

                "importance_std": round(
                    float(weighted_std), 4
                )

            })

        # STEP 9: RANK FEATURES

        feature_results.sort(
            key=lambda item: item["permutation_importance"],
            reverse=True
        )

        # STEP 10: RETURN RESULTS

        return {

            "success": True,

            "analysis_type": "Regional Permutation Importance",

            "location": {
                "state": matched_state,
                "district": matched_district or "All Districts"
            },

            "filters": {
                "crop": matched_crop or "All Crops",
                "season": matched_season or "All Seasons"
            },

            "records_matched": total_records,

            "records_analyzed": total_analyzed,

            "model_sample_counts": model_sample_counts,

            "target_unit": "kg/ha",

            "interpretation": {
                "method": (
                    "Increase in prediction MAE after randomly "
                    "shuffling one feature."
                ),
                "positive_value": (
                    "The model relies on this feature for prediction."
                ),
                "negative_value": (
                    "Shuffling this feature improved model MAE "
                    "on the sampled records."
                ),
                "warning": (
                    "Feature importance measures model reliance, "
                    "not real-world causation."
                )
            },

            "feature_impacts": feature_results

        }

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Productivity factor analysis failed: {str(error)}"
        )

# ==========================================
# 20. ECONOMIST: AGRICULTURAL FORECASTING
# ==========================================

@app.get("/forecasting/filters")
def forecasting_filters():
    try:
        return get_forecast_filters()
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.get("/forecasting/summary")
def forecasting_summary():
    try:
        return get_forecast_summary()
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.get("/forecasting/yield")
def forecasting_yield(
    state: str,
    district: str,
    crop: str,
    season: str
):
    try:
        result = get_yield_forecast(
            state, district, crop, season
        )

        if not result:
            raise HTTPException(
                status_code=404,
                detail="No forecast found for selected filters."
            )

        return {
            "success": True,
            "state": state,
            "district": district,
            "crop": crop,
            "season": season,
            "unit": "kg/ha",
            "forecasts": result
        }

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))



# ==========================================
# 21. FARMER: SMART AGRICULTURAL ADVISOR
# ==========================================

@app.get("/farmer/smart-advisor")
def smart_advisor(
    state: str,
    district: str,
    crop: str,
    season: str
):

    try:

        # STEP 1: VALIDATE INPUTS

        matched_state = match_category(
            state,
            INDIAN_OPTIONS["states"]
        )

        if matched_state is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid state selected."
            )

        valid_districts = INDIAN_OPTIONS["districts"].get(
            matched_state, []
        )

        matched_district = match_category(
            district,
            valid_districts
        )

        if matched_district is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid district selected."
            )

        matched_crop = match_category(
            crop,
            INDIAN_OPTIONS["crops"]
        )

        if matched_crop is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid crop selected."
            )

        matched_season = match_category(
            season,
            INDIAN_OPTIONS["seasons"]
        )

        if matched_season is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid season selected."
            )

        # STEP 2: FILTER HISTORICAL RECORDS

        advisor_data = feature_data[
            (feature_data["State"] == matched_state) &
            (feature_data["District"] == matched_district) &
            (feature_data["Crop"] == matched_crop) &
            (feature_data["Season"] == matched_season)
        ].copy()

        if advisor_data.empty:
            raise HTTPException(
                status_code=404,
                detail="No historical records found for this selection."
            )

        # STEP 3: CALCULATE HISTORICAL STATISTICS

        features = [
            "Nitrogen",
            "Phosphorus",
            "Potassium",
            "Fertilizer",
            "Pesticide"
        ]

        historical_insights = {}

        for column in features:

            values = pd.to_numeric(
                advisor_data[column],
                errors="coerce"
            ).dropna()

            if values.empty:
                continue

            historical_insights[column] = {
                "average": round(float(values.mean()), 2),
                "median": round(float(values.median()), 2),
                "minimum": round(float(values.min()), 2),
                "maximum": round(float(values.max()), 2)
            }

        # STEP 4: RETURN ADVISOR RESULTS

        return {
            "success": True,

            "location": {
                "state": matched_state,
                "district": matched_district
            },

            "crop": matched_crop,
            "season": matched_season,

            "historical_records": len(advisor_data),

            "historical_insights": historical_insights,

            "data_note": (
                "These values describe historical dataset records. "
                "Their measurement units are not documented. "
                "They are not fertilizer or pesticide dosage recommendations."
            ),

            "safety_guidance": [
                "Get your soil tested before deciding fertilizer requirements.",
                "Consult your local agricultural extension officer.",
                "Use pesticides only when necessary and follow the product label."
            ]
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Smart Advisor failed: {str(error)}"
        )



# ==========================================
# 22. FARMER: WEATHER & RAINFALL INSIGHTS
# ==========================================

@app.get("/farmer/weather-insights")
def farmer_weather_insights():

    try:

        weather_data = feature_data.copy()

        weather_features = [
            "Temperature",
            "Rainfall",
            "Humidity"
        ]

        weather_summary = {}

        for column in weather_features:

            values = pd.to_numeric(
                weather_data[column],
                errors="coerce"
            ).dropna()

            if values.empty:
                continue

            weather_summary[column] = {
                "average": round(float(values.mean()), 2),
                "minimum": round(float(values.min()), 2),
                "maximum": round(float(values.max()), 2)
            }

        # Year-wise environmental trends

        yearly_data = weather_data.groupby("Year").agg(
            average_temperature=("Temperature", "mean"),
            average_rainfall=("Rainfall", "mean"),
            average_humidity=("Humidity", "mean"),
            records=("Year", "count")
        ).reset_index()

        yearly_data = yearly_data.round(2)

        return {
            "success": True,

            "records_analyzed": len(weather_data),

            "weather_summary": weather_summary,

            "yearly_trends": yearly_data.to_dict(
                orient="records"
            ),

            "data_note": (
                "Insights are calculated from historical "
                "agricultural dataset records, not live weather observations."
            )
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Weather insights failed: {str(error)}"
        )
