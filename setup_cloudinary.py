"""
Run this once to add your Cloudinary credentials to backend/.env

Usage:
    python setup_cloudinary.py

You can get your credentials from:
  1. Go to https://cloudinary.com and sign in (or create a free account)
  2. From the Dashboard, copy: Cloud Name, API Key, API Secret
"""

from pathlib import Path
import re

ENV_PATH = Path(__file__).parent / "backend" / ".env"


def set_env_key(content: str, key: str, value: str) -> str:
    """Replace or append a key=value line in the .env content."""
    pattern = rf"^{re.escape(key)}=.*$"
    replacement = f"{key}={value}"
    if re.search(pattern, content, flags=re.MULTILINE):
        return re.sub(pattern, replacement, content, flags=re.MULTILINE)
    return content.rstrip("\n") + f"\n{replacement}\n"


def main():
    print("\n=== MiniSocial — Cloudinary Setup ===\n")
    print("Get your free credentials from https://cloudinary.com → Dashboard\n")

    cloud_name  = input("Cloud Name   : ").strip()
    api_key     = input("API Key      : ").strip()
    api_secret  = input("API Secret   : ").strip()

    if not all([cloud_name, api_key, api_secret]):
        print("\n✗  All three fields are required. Nothing was saved.")
        return

    content = ENV_PATH.read_text(encoding="utf-8")
    content = set_env_key(content, "CLOUDINARY_CLOUD_NAME",  cloud_name)
    content = set_env_key(content, "CLOUDINARY_API_KEY",     api_key)
    content = set_env_key(content, "CLOUDINARY_API_SECRET",  api_secret)
    ENV_PATH.write_text(content, encoding="utf-8")

    print(f"\n✓  Credentials saved to {ENV_PATH}")
    print("  Restart the backend server for changes to take effect.")
    print("  Then try uploading a profile picture or post image.\n")


if __name__ == "__main__":
    main()
