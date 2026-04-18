import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

os.environ.setdefault("DATABASE_URL", f"sqlite+pysqlite:///{ROOT}/tests/test.db")
os.environ.setdefault("ANTHROPIC_API_KEY", "")
os.environ.setdefault("APP_SECRET_KEY", "test-secret")
