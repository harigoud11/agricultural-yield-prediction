import pandas as pd
from decision_tree_backend.database import get_db_connection


def main():
    print("Connecting to MySQL...")
    connection = get_db_connection()

    try:
        query = """
        SELECT
            State,
            District,
            Crop,
            Season,
            Year,
            Yield
        FROM agricultural_records
        """
        df = pd.read_sql(query, connection)
    finally:
        connection.close()

    print("\nMYSQL DATASET CHECK")
    print("-------------------")
    print("Dataset shape:", df.shape)
    print("Total records:", len(df))

    if df.empty:
        print("\nNo records were returned from agricultural_records.")
        return

    print("\nYEAR RANGE")
    print("----------")
    print(f"{df['Year'].min()} - {df['Year'].max()}")

    print("\nMISSING VALUES")
    print("--------------")
    print(df[["State", "District", "Crop", "Season", "Year", "Yield"]].isna().sum())

    print("\nBUILDING ANNUAL DATA...")
    annual_data = (
        df.groupby(
            ["State", "District", "Crop", "Season", "Year"],
            as_index=False
        )
        .agg(Yield=("Yield", "mean"))
    )

    coverage = (
        annual_data.groupby(["State", "District", "Crop", "Season"])
        .agg(
            Unique_Years=("Year", "nunique"),
            First_Year=("Year", "min"),
            Last_Year=("Year", "max")
        )
        .reset_index()
    )

    coverage["Category"] = pd.cut(
        coverage["Unique_Years"],
        bins=[0, 9, 29, float("inf")],
        labels=["Insufficient", "Moderate", "Strong"]
    )

    print("\nANNUAL DATASET")
    print("--------------")
    print("Annual dataset shape:", annual_data.shape)
    print("Unique State-District-Crop-Season combinations:", len(coverage))

    print("\nFORECAST COVERAGE COUNTS")
    print("------------------------")
    print(
        coverage["Category"]
        .value_counts()
        .reindex(["Strong", "Moderate", "Insufficient"], fill_value=0)
    )

    print("\nFORECAST COVERAGE PERCENTAGES")
    print("-----------------------------")
    print(
        coverage["Category"]
        .value_counts(normalize=True)
        .mul(100)
        .reindex(["Strong", "Moderate", "Insufficient"], fill_value=0)
        .round(2)
    )

    print("\nLAST OBSERVATION YEAR DISTRIBUTION")
    print("----------------------------------")
    print(coverage["Last_Year"].value_counts().sort_index().tail(10))

    print("\nCHECK COMPLETED.")


if __name__ == "__main__":
    main()
