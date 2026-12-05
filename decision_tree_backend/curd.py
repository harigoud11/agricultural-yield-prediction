
# ============================================
# AGRICULTURAL YIELD PREDICTION
# DATABASE CRUD OPERATIONS
# ============================================

try:
    from .database import get_db_connection
except ImportError:
    from database import get_db_connection


# Columns allowed for agricultural records.
ALLOWED_FIELDS = {
    "Year",
    "Region",
    "Crop",
    "Season",
    "Temperature",
    "Rainfall",
    "Humidity",
    "Soil Type",
    "pH",
    "Nitrogen",
    "Phosphorus",
    "Potassium",
    "Fertilizer",
    "Pesticide",
    "Yield",
    "State",
    "District",
    "temp_src",
    "rain_src",
    "pest_src"
}


# ============================================
# CREATE
# ============================================

def create_agricultural_record(data):

    if not data:
        raise ValueError("Record data cannot be empty.")

    unknown_fields = set(data.keys()) - ALLOWED_FIELDS

    if unknown_fields:
        raise ValueError(
            f"Invalid fields: {unknown_fields}"
        )

    missing_fields = ALLOWED_FIELDS - set(data.keys())

    if missing_fields:
        raise ValueError(
            f"Missing required fields: {missing_fields}"
        )

    columns = list(data.keys())

    column_names = ", ".join(
        f"`{column}`" for column in columns
    )

    placeholders = ", ".join(["%s"] * len(columns))

    query = f"""
        INSERT INTO agricultural_records
        ({column_names})
        VALUES ({placeholders})
    """

    values = tuple(data[column] for column in columns)

    connection = get_db_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(query, values)

        connection.commit()

        return cursor.lastrowid

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()

        connection.close()


# ============================================
# READ ALL RECORDS
# ============================================

def get_all_agricultural_records(limit=100, offset=0):

    if not 1 <= limit <= 1000:
        raise ValueError("Limit must be between 1 and 1000.")

    if offset < 0:
        raise ValueError("Offset cannot be negative.")

    query = """
        SELECT *
        FROM agricultural_records
        ORDER BY id DESC
        LIMIT %s OFFSET %s
    """

    connection = get_db_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(query, (limit, offset))

        return cursor.fetchall()

    finally:
        if cursor:
            cursor.close()

        connection.close()


# ============================================
# READ ONE RECORD
# ============================================

def get_agricultural_record_by_id(record_id):

    query = """
        SELECT *
        FROM agricultural_records
        WHERE id = %s
    """

    connection = get_db_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(query, (record_id,))

        return cursor.fetchone()

    finally:
        if cursor:
            cursor.close()

        connection.close()


# ============================================
# UPDATE RECORD
# ============================================

def update_agricultural_record(record_id, data):

    if not data:
        raise ValueError("Update data cannot be empty.")

    unknown_fields = set(data.keys()) - ALLOWED_FIELDS

    if unknown_fields:
        raise ValueError(
            f"Invalid fields: {unknown_fields}"
        )

    columns = list(data.keys())

    update_values = ", ".join(
        f"`{column}` = %s" for column in columns
    )

    query = f"""
        UPDATE agricultural_records
        SET {update_values}
        WHERE id = %s
    """

    values = tuple(data[column] for column in columns)
    values += (record_id,)

    connection = get_db_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(query, values)

        connection.commit()

        return cursor.rowcount

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()

        connection.close()


# ============================================
# DELETE RECORD
# ============================================

def delete_agricultural_record(record_id):

    query = """
        DELETE FROM agricultural_records
        WHERE id = %s
    """

    connection = get_db_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        cursor.execute(query, (record_id,))

        connection.commit()

        return cursor.rowcount

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()

        connection.close()
