
from pathlib import Path
import os

import mysql.connector
from dotenv import load_dotenv


# Locate the project root
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(ENV_PATH)


# Database configuration from .env
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME", "agricultural_yield_db")
}


def get_db_connection():

    if not DB_CONFIG["password"]:
        raise ValueError("Database password is missing from the .env file.")

    config = DB_CONFIG.copy()

    # Enable TLS when a CA certificate is configured
    ssl_ca = os.getenv("DB_SSL_CA")

    if ssl_ca:
        ca_path = Path(ssl_ca)

        if not ca_path.is_absolute():
            ca_path = BASE_DIR / ca_path

        if not ca_path.is_file():
            raise FileNotFoundError(
                f"Database CA certificate not found: {ca_path}"
            )

        config.update({
            "ssl_ca": str(ca_path),
            "ssl_verify_cert": (
                os.getenv("DB_SSL_VERIFY_CERT", "true").lower() == "true"
            ),
            "ssl_verify_identity": (
                os.getenv("DB_SSL_VERIFY_IDENTITY", "true").lower() == "true"
            )
        })

    return mysql.connector.connect(**config)
