"""
Interactive script to create a SmartFace Administrator account safely.
Usage:
    python scripts/create_admin.py
"""
import getpass
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from apps.accounts.models import User


def main():
    username = input("Admin username [admin]: ").strip() or "admin"
    email = input("Admin email: ").strip() or None
    first_name = input("First name [System]: ").strip() or "System"
    last_name = input("Last name [Admin]: ").strip() or "Admin"
    password = getpass.getpass("Admin password (min 8 chars): ")
    confirm = getpass.getpass("Confirm password: ")

    if password != confirm or len(password) < 8:
        print("[ERROR] Passwords must match and be at least 8 characters.")
        sys.exit(1)

    if User.objects.filter(username=username).exists():
        print(f"[ERROR] User '{username}' already exists.")
        sys.exit(1)

    User.objects.create_superuser(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name,
        role=User.Role.ADMIN,
    )
    print(f"[OK] Administrator account '{username}' created successfully.")


if __name__ == "__main__":
    main()
