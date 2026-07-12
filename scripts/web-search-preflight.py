#!/usr/bin/env python3
"""Print a content-safe web-search readiness summary without searching."""
from __future__ import annotations

import json
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from qq_hermes_bridge import config_utils, search_config, search_preflight


def main() -> int:
    config_utils.load_dotenv(BASE_DIR / ".env")
    result = search_preflight.build_preflight(
        search_config.load_search_config(),
        dotenv_path=BASE_DIR / ".env",
    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["ready_role_count"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
