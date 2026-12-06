
from pathlib import Path
import numpy as np
import joblib
import pandas as pd

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from sklearn.inspection import permutation_importance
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
# 4. LOAD SMALL CROP AVAILABILITY DATA
# ==========================================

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


# This table contains only 5,329 rows; the full agricultural
# records table is queried only when an endpoint needs its data.
availability_data = load_availability_data()

print("Crop availability data loaded:", len(availability_data))


# ==========================================
# 5. DROPDOWN OPTIONS
# Generated later using small SQL DISTINCT queries.
# ==========================================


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

    missing_features = [
        column
        for column in NUMERICAL_FEATURES
        if provided_features.get(column) is None
    ]

    estimated_features = {}
    auto_filled_features = {}

    if not missing_features:
        return (
            provided_features.copy(),
            {},
            "All numerical inputs provided by farmer"
        )

    # Preserve the original fallback priority
    fallback_options = [
        (
            "State + District + Crop + Season",
            "WHERE State = %s AND District = %s AND Crop = %s AND Season = %s",
            (state, district, crop, season)
        ),
        (
            "Crop + Season",
            "WHERE Crop = %s AND Season = %s",
            (crop, season)
        ),
        (
            "Crop",
            "WHERE Crop = %s",
            (crop,)
        ),
        (
            "Overall historical dataset",
            "",
            ()
        )
    ]

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        historical_filter = None
        fallback_level = None

        # Find the first fallback level containing records
        for level, where_clause, params in fallback_options:

            query = f"""
                SELECT 1
                FROM agricultural_records
                {where_clause}
                LIMIT 1
            """

            cursor.execute(query, params)

            if cursor.fetchone() is not None:

                historical_filter = (where_clause, params)
                fallback_level = level
                break

        if historical_filter is None:
            raise ValueError(
                "No historical agricultural records available."
            )

        where_clause, params = historical_filter

        # Estimate only missing numerical features
        for column in NUMERICAL_FEATURES:

            farmer_value = provided_features.get(column)

            if farmer_value is not None:

                estimated_features[column] = farmer_value
                continue

            # Calculate the exact median in the database
            # without downloading the entire dataset.

            median_query = f"""
                SELECT AVG(median_value)
                FROM (
                    SELECT
                        `{column}` AS median_value,
                        ROW_NUMBER() OVER (
                            ORDER BY `{column}`
                        ) AS row_num,
                        COUNT(*) OVER () AS total_rows
                    FROM agricultural_records
                    {where_clause}
                    AND `{column}` IS NOT NULL
                ) AS ranked_data
                WHERE row_num IN (
                    FLOOR((total_rows + 1) / 2),
                    FLOOR((total_rows + 2) / 2)
                )
            """ if where_clause else f"""
                SELECT AVG(median_value)
                FROM (
                    SELECT
                        `{column}` AS median_value,
                        ROW_NUMBER() OVER (
                            ORDER BY `{column}`
                        ) AS row_num,
                        COUNT(*) OVER () AS total_rows
                    FROM agricultural_records
                    WHERE `{column}` IS NOT NULL
                ) AS ranked_data
                WHERE row_num IN (
                    FLOOR((total_rows + 1) / 2),
                    FLOOR((total_rows + 2) / 2)
                )
            """

            cursor.execute(median_query, params)
            result = cursor.fetchone()

            median_value = result[0] if result else None

            if median_value is None:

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

    finally:
        cursor.close()
        connection.close()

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
        "http://127.0.0.1:5500",
        "https://agricultural-yield-frontend.onrender.com"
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

# ==========================================
# 5. BUILD DROPDOWN OPTIONS USING SQL
# ==========================================

def load_indian_options():

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        # Get all states
        cursor.execute("""
            SELECT DISTINCT State
            FROM agricultural_records
            WHERE State IS NOT NULL
            ORDER BY State
        """)

        states = [row[0] for row in cursor.fetchall()]

        # Get districts grouped by state
        cursor.execute("""
            SELECT DISTINCT State, District
            FROM agricultural_records
            WHERE State IS NOT NULL
              AND District IS NOT NULL
            ORDER BY State, District
        """)

        district_rows = cursor.fetchall()

        districts = {}

        for state, district in district_rows:
            districts.setdefault(state, []).append(district)

        # Get all crops
        cursor.execute("""
            SELECT DISTINCT Crop
            FROM agricultural_records
            WHERE Crop IS NOT NULL
            ORDER BY Crop
        """)

        crops = [row[0] for row in cursor.fetchall()]

        # Get all seasons
        cursor.execute("""
            SELECT DISTINCT Season
            FROM agricultural_records
            WHERE Season IS NOT NULL
            ORDER BY Season
        """)

        seasons = [row[0] for row in cursor.fetchall()]

        # Get all soil types
        cursor.execute("""
            SELECT DISTINCT `Soil Type`
            FROM agricultural_records
            WHERE `Soil Type` IS NOT NULL
            ORDER BY `Soil Type`
        """)

        soil_types = [row[0] for row in cursor.fetchall()]

        # Get soil types grouped by state and district
        cursor.execute("""
            SELECT DISTINCT State, District, `Soil Type`
            FROM agricultural_records
            WHERE State IS NOT NULL
              AND District IS NOT NULL
              AND `Soil Type` IS NOT NULL
            ORDER BY State, District, `Soil Type`
        """)

        soil_rows = cursor.fetchall()

        soil_types_by_district = {}

        for state, district, soil_type in soil_rows:

            soil_types_by_district.setdefault(
                state, {}
            )

            soil_types_by_district[state].setdefault(
                district, []
            )

            soil_types_by_district[state][district].append(
                soil_type
            )

        return {
            "states": states,
            "districts": districts,
            "crops": crops,
            "seasons": seasons,
            "soil_types": soil_types,
            "soil_types_by_district": soil_types_by_district
        }

    finally:
        cursor.close()
        connection.close()


# Generate dropdown options using small DISTINCT queries
INDIAN_OPTIONS = load_indian_options()

print("SQL-based dropdown options generated successfully!")
print("Total states:", len(INDIAN_OPTIONS["states"]))
print("Total crops:", len(INDIAN_OPTIONS["crops"]))

@app.get("/indian-options")
def get_indian_options():
    return INDIAN_OPTIONS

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

    connection = None
    cursor = None

    try:

        connection = get_db_connection()
        cursor = connection.cursor()

        query = """
            SELECT
                COUNT(*) AS total_records,
                COUNT(DISTINCT State) AS total_states,
                COUNT(DISTINCT District) AS total_districts,
                COUNT(DISTINCT Crop) AS total_crops,
                COUNT(DISTINCT Season) AS total_seasons,
                MIN(Year) AS starting_year,
                MAX(Year) AS latest_year
            FROM agricultural_records
        """

        cursor.execute(query)
        result = cursor.fetchone()

        return {
            "total_records": int(result[0]),
            "total_states": int(result[1]),
            "total_districts": int(result[2]),
            "total_crops": int(result[3]),
            "total_seasons": int(result[4]),
            "starting_year": int(result[5]),
            "latest_year": int(result[6])
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# ==========================================
# 16. ANALYTICS: CROP PERFORMANCE
# ==========================================

@app.get("/analytics/crop-performance")
def crop_performance():

    connection = None
    cursor = None

    try:

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                Crop,
                COUNT(Yield) AS records,
                ROUND(AVG(Yield), 2) AS average_yield,
                ROUND(MIN(Yield), 2) AS minimum_yield,
                ROUND(MAX(Yield), 2) AS maximum_yield
            FROM agricultural_records
            WHERE Crop IS NOT NULL
            GROUP BY Crop
            ORDER BY Crop
        """

        cursor.execute(query)

        crop_stats = cursor.fetchall()

        return {
            "crop_performance": [
                {
                    "Crop": row["Crop"],
                    "records": int(row["records"]),
                    "average_yield": float(row["average_yield"]),
                    "minimum_yield": float(row["minimum_yield"]),
                    "maximum_yield": float(row["maximum_yield"])
                }
                for row in crop_stats
            ]
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

# ==========================================
# 17. ANALYTICS: STATE PERFORMANCE
# ==========================================

@app.get("/analytics/state-performance")
def state_performance(crop: str = None):

    connection = None
    cursor = None

    try:

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if crop:

            query = """
                SELECT
                    State,
                    COUNT(Yield) AS records,
                    ROUND(AVG(Yield), 2) AS average_yield,
                    ROUND(MIN(Yield), 2) AS minimum_yield,
                    ROUND(MAX(Yield), 2) AS maximum_yield,
                    COUNT(DISTINCT Crop) AS total_crops
                FROM agricultural_records
                WHERE Crop = %s
                  AND State IS NOT NULL
                GROUP BY State
                ORDER BY State
            """

            cursor.execute(query, (crop,))

        else:

            query = """
                SELECT
                    State,
                    COUNT(Yield) AS records,
                    ROUND(AVG(Yield), 2) AS average_yield,
                    ROUND(MIN(Yield), 2) AS minimum_yield,
                    ROUND(MAX(Yield), 2) AS maximum_yield,
                    COUNT(DISTINCT Crop) AS total_crops
                FROM agricultural_records
                WHERE State IS NOT NULL
                GROUP BY State
                ORDER BY State
            """

            cursor.execute(query)

        state_stats = cursor.fetchall()

        return {
            "selected_crop": crop if crop else "All Crops",

            "state_performance": [
                {
                    "State": row["State"],
                    "records": int(row["records"]),
                    "average_yield": float(row["average_yield"]),
                    "minimum_yield": float(row["minimum_yield"]),
                    "maximum_yield": float(row["maximum_yield"]),
                    "total_crops": int(row["total_crops"])
                }
                for row in state_stats
            ]
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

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


@app.get("/factor-analysis/options")
def get_factor_analysis_options(
    state: str,
    district: str | None = None
):
    connection = None
    cursor = None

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

        matched_district = None

        # Validate district if provided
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
                    detail="Invalid district selected."
                )

        connection = get_db_connection()
        cursor = connection.cursor()

        # Query crops and seasons directly from TiDB
        if matched_district:

            query = """
                SELECT DISTINCT Crop, Season
                FROM agricultural_records
                WHERE State = %s
                  AND District = %s
                  AND Crop IS NOT NULL
                  AND Season IS NOT NULL
                ORDER BY Crop, Season
            """

            cursor.execute(
                query,
                (matched_state, matched_district)
            )

        else:

            query = """
                SELECT DISTINCT Crop, Season
                FROM agricultural_records
                WHERE State = %s
                  AND Crop IS NOT NULL
                  AND Season IS NOT NULL
                ORDER BY Crop, Season
            """

            cursor.execute(
                query,
                (matched_state,)
            )

        rows = cursor.fetchall()

        crops = sorted(set(row[0] for row in rows))
        seasons = sorted(set(row[1] for row in rows))

        return {
            "state": matched_state,
            "district": matched_district or "All Districts",
            "crops": crops,
            "seasons": seasons
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()



# ==========================================
# 19A. ECONOMIST: PRODUCTIVITY FACTOR ANALYSIS
# REGIONAL PERMUTATION IMPORTANCE
# ==========================================

@app.get("/analytics/productivity-factor-analysis")
def productivity_factor_analysis(
    state: str,
    district: str | None = None,
    crop: str | None = None,
    season: str | None = None
):

    connection = None
    cursor = None

    SAMPLE_LIMIT = 120
    MINIMUM_SAMPLES = 10
    REPEATS = 3

    try:

        # ----------------------------------
        # STEP 1: VALIDATE FILTERS
        # ----------------------------------

        matched_state = match_category(
            state,
            INDIAN_OPTIONS["states"]
        )

        if matched_state is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid State selected."
            )

        matched_district = None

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
                    detail="Invalid District selected."
                )

        matched_crop = None

        if crop:
            matched_crop = match_category(
                crop,
                INDIAN_OPTIONS["crops"]
            )

            if matched_crop is None:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid Crop selected."
                )

        matched_season = None

        if season:
            matched_season = match_category(
                season,
                INDIAN_OPTIONS["seasons"]
            )

            if matched_season is None:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid Season selected."
                )

        # ----------------------------------
        # STEP 2: BUILD DATABASE FILTERS
        # ----------------------------------

        conditions = [
            "`State` = %s",
            "`Yield` IS NOT NULL"
        ]

        parameters = [matched_state]

        if matched_district:
            conditions.append("`District` = %s")
            parameters.append(matched_district)

        if matched_crop:
            conditions.append("`Crop` = %s")
            parameters.append(matched_crop)

        if matched_season:
            conditions.append("`Season` = %s")
            parameters.append(matched_season)

        # Exclude incomplete model inputs.
        for feature in MODEL_FEATURES:
            conditions.append(f"`{feature}` IS NOT NULL")

        base_where = " AND ".join(conditions)

        # ----------------------------------
        # STEP 3: CONNECT TO DATABASE
        # ----------------------------------

        connection = get_db_connection()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            f"""
            SELECT COUNT(*) AS total
            FROM agricultural_records
            WHERE {base_where}
            """,
            tuple(parameters)
        )

        records_matched = int(
            cursor.fetchone()["total"]
        )

        if records_matched == 0:
            raise HTTPException(
                status_code=404,
                detail="No historical records found for these filters."
            )

        # ----------------------------------
        # STEP 4: PREPARE MODEL GROUPS
        # ----------------------------------

        model_groups = [

            (
                "Sugarcane Random Forest",
                sugarcane_model,
                True
            ),

            (
                "Other Crops Random Forest",
                other_crops_model,
                False
            )
        ]

        feature_totals = np.zeros(
            len(MODEL_FEATURES),
            dtype=float
        )

        std_totals = np.zeros(
            len(MODEL_FEATURES),
            dtype=float
        )

        total_weight = 0
        records_analyzed = 0

        model_sample_counts = {}

        # ----------------------------------
        # STEP 5: ANALYZE EACH MODEL
        # ----------------------------------

        selected_columns = ", ".join(
            f"`{feature}`"
            for feature in MODEL_FEATURES
        )

        for model_name, selected_model, is_sugarcane in model_groups:

            group_conditions = list(conditions)
            group_parameters = list(parameters)

            if is_sugarcane:

                group_conditions.append("`Crop` = %s")
                group_parameters.append(SUGARCANE_CROP)

            else:

                group_conditions.append("`Crop` <> %s")
                group_parameters.append(SUGARCANE_CROP)

            group_where = " AND ".join(group_conditions)

            query = f"""
                SELECT
                    {selected_columns},
                    `Yield`
                FROM agricultural_records
                WHERE {group_where}
                ORDER BY RAND()
                LIMIT %s
            """

            cursor.execute(
                query,
                tuple(group_parameters + [SAMPLE_LIMIT])
            )

            rows = cursor.fetchall()

            sample = pd.DataFrame(rows)

            # ----------------------------------
            # Skip groups with insufficient data
            # ----------------------------------

            if len(sample) < MINIMUM_SAMPLES:

                model_sample_counts[model_name] = 0
                continue

            # ----------------------------------
            # Prepare numerical columns
            # ----------------------------------

            for feature in [
                "Year",
                *NUMERICAL_FEATURES
            ]:

                sample[feature] = pd.to_numeric(
                    sample[feature],
                    errors="coerce"
                )

            sample["Yield"] = pd.to_numeric(
                sample["Yield"],
                errors="coerce"
            )

            sample = sample.dropna(
                subset=MODEL_FEATURES + ["Yield"]
            )

            if len(sample) < MINIMUM_SAMPLES:

                model_sample_counts[model_name] = 0
                continue

            X = sample[MODEL_FEATURES]

            y = sample["Yield"]

            # ----------------------------------
            # REAL PERMUTATION IMPORTANCE
            # ----------------------------------

            result = permutation_importance(

                selected_model,

                X,

                y,

                scoring="neg_mean_absolute_error",

                n_repeats=REPEATS,

                random_state=42,

                n_jobs=1
            )

            weight = len(sample)

            feature_totals += (
                result.importances_mean * weight
            )

            std_totals += (
                result.importances_std * weight
            )

            total_weight += weight

            records_analyzed += weight

            model_sample_counts[model_name] = weight

        # ----------------------------------
        # STEP 6: CHECK ANALYSIS RESULTS
        # ----------------------------------

        if total_weight == 0:

            raise HTTPException(
                status_code=422,
                detail=(
                    "Not enough valid historical records "
                    "to perform factor analysis."
                )
            )

        # ----------------------------------
        # STEP 7: COMBINE MODEL IMPORTANCE
        # ----------------------------------

        average_importance = (
            feature_totals / total_weight
        )

        average_std = (
            std_totals / total_weight
        )

        feature_impacts = [

            {
                "feature": feature,

                "permutation_importance": round(
                    float(importance),
                    2
                ),

                "importance_std": round(
                    float(std),
                    2
                )
            }

            for feature, importance, std in zip(
                MODEL_FEATURES,
                average_importance,
                average_std
            )
        ]

        # ----------------------------------
        # STEP 8: RETURN RESULTS
        # ----------------------------------

        return {

            "success": True,

            "location": {

                "state": matched_state,

                "district": (
                    matched_district
                    if matched_district
                    else "All Districts"
                )
            },

            "filters": {

                "crop": (
                    matched_crop
                    if matched_crop
                    else "All Crops"
                ),

                "season": (
                    matched_season
                    if matched_season
                    else "All Seasons"
                )
            },

            "records_matched": records_matched,

            "records_analyzed": records_analyzed,

            "analysis_type": (
                "Regional permutation importance "
                "(MAE increase)"
            ),

            "model_sample_counts": model_sample_counts,

            "feature_impacts": feature_impacts,

            "interpretation": {

                "positive_value": (
                    "A positive value means shuffling that "
                    "factor increased the model's mean "
                    "absolute prediction error. Larger "
                    "values indicate greater model reliance "
                    "in the analyzed sample."
                ),

                "warning": (
                    "This is a model-reliance diagnostic, "
                    "not proof of cause or a guarantee of "
                    "future yield. Results depend on the "
                    "selected region and sampled records. "
                    "Historical records may overlap model "
                    "training data."
                )
            }
        }

    except HTTPException:

        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Factor analysis failed: {str(error)}"
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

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
    connection = None
    cursor = None

    try:
        # STEP 1: VALIDATE INPUTS
        matched_state = match_category(state, INDIAN_OPTIONS["states"])
        if matched_state is None:
            raise HTTPException(status_code=400, detail="Invalid state selected.")

        valid_districts = INDIAN_OPTIONS["districts"].get(matched_state, [])
        matched_district = match_category(district, valid_districts)
        if matched_district is None:
            raise HTTPException(status_code=400, detail="Invalid district selected.")

        matched_crop = match_category(crop, INDIAN_OPTIONS["crops"])
        if matched_crop is None:
            raise HTTPException(status_code=400, detail="Invalid crop selected.")

        matched_season = match_category(season, INDIAN_OPTIONS["seasons"])
        if matched_season is None:
            raise HTTPException(status_code=400, detail="Invalid season selected.")

        # STEP 2: FETCH ONLY THE FIVE REQUIRED COLUMNS
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT Nitrogen, Phosphorus, Potassium, Fertilizer, Pesticide
            FROM agricultural_records
            WHERE State = %s
              AND District = %s
              AND Crop = %s
              AND Season = %s
            """,
            (matched_state, matched_district, matched_crop, matched_season)
        )
        rows = cursor.fetchall()

        if not rows:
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
        for index, column in enumerate(features):
            values = [
                float(row[index])
                for row in rows
                if row[index] is not None
            ]

            if not values:
                continue

            historical_insights[column] = {
                "average": round(sum(values) / len(values), 2),
                "median": round(float(pd.Series(values).median()), 2),
                "minimum": round(min(values), 2),
                "maximum": round(max(values), 2)
            }

        return {
            "success": True,
            "location": {
                "state": matched_state,
                "district": matched_district
            },
            "crop": matched_crop,
            "season": matched_season,
            "historical_records": len(rows),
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
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ==========================================
# 22. FARMER: WEATHER & RAINFALL INSIGHTS
# ==========================================

@app.get("/farmer/weather-insights")
def farmer_weather_insights():
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Overall historical weather summary, calculated in the database.
        cursor.execute(
            """
            SELECT
                COUNT(*) AS records_analyzed,
                ROUND(AVG(Temperature), 2) AS temperature_average,
                ROUND(MIN(Temperature), 2) AS temperature_minimum,
                ROUND(MAX(Temperature), 2) AS temperature_maximum,
                ROUND(AVG(Rainfall), 2) AS rainfall_average,
                ROUND(MIN(Rainfall), 2) AS rainfall_minimum,
                ROUND(MAX(Rainfall), 2) AS rainfall_maximum,
                ROUND(AVG(Humidity), 2) AS humidity_average,
                ROUND(MIN(Humidity), 2) AS humidity_minimum,
                ROUND(MAX(Humidity), 2) AS humidity_maximum
            FROM agricultural_records
            """
        )
        summary_row = cursor.fetchone()

        weather_summary = {}
        for feature, prefix in [
            ("Temperature", "temperature"),
            ("Rainfall", "rainfall"),
            ("Humidity", "humidity")
        ]:
            average = summary_row[f"{prefix}_average"]
            minimum = summary_row[f"{prefix}_minimum"]
            maximum = summary_row[f"{prefix}_maximum"]

            if average is not None:
                weather_summary[feature] = {
                    "average": float(average),
                    "minimum": float(minimum),
                    "maximum": float(maximum)
                }

        # Year-wise environmental trends, grouped by the database.
        cursor.execute(
            """
            SELECT
                Year,
                ROUND(AVG(Temperature), 2) AS average_temperature,
                ROUND(AVG(Rainfall), 2) AS average_rainfall,
                ROUND(AVG(Humidity), 2) AS average_humidity,
                COUNT(Year) AS records
            FROM agricultural_records
            WHERE Year IS NOT NULL
            GROUP BY Year
            ORDER BY Year
            """
        )
        yearly_rows = cursor.fetchall()

        yearly_trends = []
        for row in yearly_rows:
            yearly_trends.append({
                "Year": int(row["Year"]),
                "average_temperature": (
                    float(row["average_temperature"])
                    if row["average_temperature"] is not None else None
                ),
                "average_rainfall": (
                    float(row["average_rainfall"])
                    if row["average_rainfall"] is not None else None
                ),
                "average_humidity": (
                    float(row["average_humidity"])
                    if row["average_humidity"] is not None else None
                ),
                "records": int(row["records"])
            })

        return {
            "success": True,
            "records_analyzed": int(summary_row["records_analyzed"]),
            "weather_summary": weather_summary,
            "yearly_trends": yearly_trends,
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
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
