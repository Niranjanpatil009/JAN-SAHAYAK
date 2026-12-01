#!/usr/bin/env python
"""Django's command-line utility (runserver, migrate, test, ...)."""
import os, sys
from pathlib import Path
from dotenv import load_dotenv

def main():
    load_dotenv(Path(__file__).resolve().parent / ".env")   # read .env BEFORE choosing settings
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)

if __name__ == "__main__":
    main()
