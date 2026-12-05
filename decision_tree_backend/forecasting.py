
import os
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FORECAST_FILE = os.path.join(
    BASE_DIR,
    "final_agricultural_yield_forecasts_2018_2050.csv"
)


def load_forecasts():
    if not os.path.exists(FORECAST_FILE):
        raise FileNotFoundError(
            f"Forecast file not found: {FORECAST_FILE}"
        )

    df = pd.read_csv(FORECAST_FILE)

    required_columns = [
        "State",
        "District",
        "Crop",
        "Season",
        "Year",
        "Predicted_Yield"
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    return df


def get_forecast_filters():
    df = load_forecasts()

    combinations = (
        df[["State", "District", "Crop", "Season"]]
        .drop_duplicates()
        .sort_values(["State", "District", "Crop", "Season"])
        .to_dict(orient="records")
    )

    return {
        "states": sorted(df["State"].dropna().unique().tolist()),
        "districts": sorted(df["District"].dropna().unique().tolist()),
        "crops": sorted(df["Crop"].dropna().unique().tolist()),
        "seasons": sorted(df["Season"].dropna().unique().tolist()),
        "years": sorted(df["Year"].dropna().astype(int).unique().tolist()),
        "combinations": combinations
    }


def get_yield_forecast(state, district, crop, season):
    df = load_forecasts()

    result = df[
        (df["State"].str.casefold() == state.casefold()) &
        (df["District"].str.casefold() == district.casefold()) &
        (df["Crop"].str.casefold() == crop.casefold()) &
        (df["Season"].str.casefold() == season.casefold())
    ].sort_values("Year")

    if result.empty:
        return []

    return result[
        ["Year", "Predicted_Yield"]
    ].to_dict(orient="records")


def get_forecast_summary():
    df = load_forecasts()

    return {
        "total_records": int(len(df)),
        "total_combinations": int(
            df[["State", "District", "Crop", "Season"]]
            .drop_duplicates()
            .shape[0]
        ),
        "start_year": int(df["Year"].min()),
        "end_year": int(df["Year"].max()),
        "average_predicted_yield": round(
            float(df["Predicted_Yield"].mean()), 2
        )
    }
