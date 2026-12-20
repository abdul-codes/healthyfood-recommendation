import os
import tempfile

# Point the app at an isolated SQLite file before app.db creates its engine.
_TEST_DIR = tempfile.mkdtemp(prefix="healthyfood-tests-")
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{os.path.join(_TEST_DIR, 'test.db')}"
os.environ.setdefault("GEMINI_API_KEY", "test-gemini-key")
