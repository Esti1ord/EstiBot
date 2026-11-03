"""Run from the dedicated speech environment, never the bridge venv."""
from pathlib import Path
import os
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[1]))
os.environ.setdefault("HF_HOME", str(root / ".runtime/hf-cache"))
os.environ.setdefault("NLTK_DATA", str(root / ".runtime/nltk-data"))
os.environ.setdefault("XDG_CACHE_HOME", str(root / ".runtime/cache"))

if __name__ == "__main__":
    import uvicorn
    from qq_hermes_bridge.voice_service import create_app

    uvicorn.run(create_app(), host="127.0.0.1", port=9880, workers=1,
                access_log=False, log_level="warning")
