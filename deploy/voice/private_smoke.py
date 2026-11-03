"""Manual sample send/recall; default command only reads preparation status."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sys

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from qq_hermes_bridge.config_utils import load_dotenv


async def run(args):
    load_dotenv(ROOT / ".env")
    token = os.environ.get("ONEBOT_ACCESS_TOKEN", "").strip()
    if not token:
        return {"status": "missing_token"}
    port = int(os.environ.get("QQ_HERMES_PORT", "18765"))
    url = f"http://127.0.0.1:{port}/voice/private-smoke"
    async with httpx.AsyncClient(timeout=40, trust_env=False, follow_redirects=False,
                                 headers={"Authorization": "Bearer " + token}) as client:
        if args.action == "status":
            response = await client.get(url)
        else:
            response = await client.post(url + f"/{args.action}/{args.sample}")
        if response.status_code == 404:
            return {"status": "bridge_reload_pending"}
        if response.status_code != 200:
            return {"status": "http_error", "code": response.status_code}
        return response.json()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("status", "send", "recall"), nargs="?", default="status")
    parser.add_argument("--sample", choices=("short", "numbers", "japanese", "zh_ja"), default="short")
    args = parser.parse_args()
    try:
        result = asyncio.run(run(args))
    except Exception as error:
        result = {"status": "operation_unconfirmed", "error_type": type(error).__name__}
    print(json.dumps(result))
    return 0 if result.get("status") in {"sent", "recalled"} or result.get("configured") else 1


if __name__ == "__main__":
    sys.exit(main())
