"""
Helper script to initialize the MySQL database and application user for SmartFace.
Prompts for MySQL root credentials safely (never hardcoded).

Usage:
    python scripts/setup_database.py
"""
import getpass
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
import pymysql

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def main():
    db_name = os.getenv("DB_NAME", "smartface_db")
    db_user = os.getenv("DB_USER", "smartface_user")
    db_password = os.getenv("DB_PASSWORD", "")
    db_host = os.getenv("DB_HOST", "127.0.0.1")
    db_port = int(os.getenv("DB_PORT", "3306"))

    if not db_password:
        print("[ERROR] DB_PASSWORD is empty in .env. Please copy .env.example to .env and set a strong DB_PASSWORD.")
        sys.exit(1)

    root_user = input("MySQL admin username [root]: ").strip() or "root"
    root_pwd = getpass.getpass(f"Password for MySQL '{root_user}': ")

    conn = pymysql.connect(host=db_host, port=db_port, user=root_user, password=root_pwd)
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
            )
            cur.execute(
                f"CREATE USER IF NOT EXISTS %s@'localhost' IDENTIFIED BY %s;",
                (db_user, db_password),
            )
            cur.execute(
                f"CREATE USER IF NOT EXISTS %s@'127.0.0.1' IDENTIFIED BY %s;",
                (db_user, db_password),
            )
            cur.execute(f"GRANT ALL PRIVILEGES ON `{db_name}`.* TO %s@'localhost';", (db_user,))
            cur.execute(f"GRANT ALL PRIVILEGES ON `{db_name}`.* TO %s@'127.0.0.1';", (db_user,))
            cur.execute("FLUSH PRIVILEGES;")
        print(f"[OK] Database '{db_name}' and user '{db_user}' are ready on {db_host}:{db_port}.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
