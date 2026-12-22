"""Shared pytest setup: load optional secrets from the untracked .env file.

Values are only placed in the process environment; they are never printed or logged.
"""

from dotenv import load_dotenv

from quantfin.paths import PROJECT_ROOT

load_dotenv(PROJECT_ROOT / ".env")
