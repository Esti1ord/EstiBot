# OpenCode proxy operations

> Retired on 2026-10-26 at the user's request because the free route was unstable.
> The bot now uses the official DeepSeek API; the local proxy is stopped and
> disabled. The setup and recovery instructions below are historical references,
> not instructions to restore the free route. See
> [current routing](official-deepseek-routing.md). Retained binaries and templates
> alone do not enable a model route or a service.

The optional opencode2api gateway provides an OpenAI-compatible endpoint to the
existing text clients. Gateway process readiness, successful generation and
successful QQ delivery are separate observations. The dashboard reports recent
generation evidence; it does not probe providers or certify delivery.

## Reproducible deployment

The reviewed Linux amd64 release is **v1.4.0** from
[jasonxu114514/opencode2api](https://github.com/jasonxu114514/opencode2api).
The release archive `opencode2api_v1.4.0_linux_amd64.tar.gz` has SHA-256
`a578bae349bfe3ea5d20b59807d88e0d7ce0231a299109a72394867eecc80a27`, verified
against the GitHub Release API at the original deployment. Other platforms need
their corresponding official asset and independently verified digest.

Download and verify the archive before extraction. Extract outside the repository
under `~/opencode2api/`, producing
`opencode2api_v1.4.0_linux_amd64/opencode2api`. Do not commit binaries, private
configuration or backups.

From the repository root, create a private configuration with a generated local
gateway credential. This intentionally refuses to overwrite an existing config:

```bash
python3 - <<'PY'
import json
import os
from pathlib import Path
import secrets

config = json.loads(Path('deploy/opencode2api/config.example.json').read_text())
config['server_keys'] = [secrets.token_urlsafe(32)]
target = Path.home() / 'opencode2api/config.json'
target.parent.mkdir(parents=True, exist_ok=True)
fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, 'w') as stream:
    json.dump(config, stream, indent=2)
    stream.write('\n')
PY
```

Use the local credential in the ignored bot environment without displaying it.
This command requires the bot virtual environment's existing `python-dotenv`
dependency. It sets only the credential and does not select a model:

```bash
./venv/bin/python - <<'PY'
import json
import os
from pathlib import Path
from dotenv import set_key

config = json.loads((Path.home() / 'opencode2api/config.json').read_text())
set_key('.env', 'OPENCODE2API_API_KEY', config['server_keys'][0])
os.chmod('.env', 0o600)
PY
```

Install the reviewed user service:

```bash
install -D -m 644 deploy/systemd/user/opencode2api.service "$HOME/.config/systemd/user/opencode2api.service"
systemctl --user daemon-reload
systemctl --user enable --now opencode2api.service
```

The template binds only to loopback, disables management and request-body logging,
keeps private runtime files outside Git, and bounds requests to sixty seconds.
Never use the literal placeholder as a live credential. The local gateway key
authenticates the bot to the proxy; it is distinct from a Zen/Go upstream key.

## Selecting and verifying a route

Back up the ignored `.env` with mode 0600 before editing. A free-primary setup
uses the following **nonsecret** routing fields, with the credential populated
separately above:

```dotenv
PRIMARY_MODEL=deepseek-v4.1-flash-free
PRIMARY_MODEL_PROVIDER=openai_compatible
PRIMARY_MODEL_URL=http://127.0.0.1:18890/v1
PRIMARY_MODEL_API_KEY_ENV=OPENCODE2API_API_KEY
PRIMARY_MODEL_SOURCE_LABEL=OpenCode anonymous proxy
VICE_MODEL=deepseek-flash
VICE_MODEL_PROVIDER=openai_compatible
VICE_MODEL_URL=https://api.deepseek.com
VICE_MODEL_API_KEY_ENV=DEEPSEEK_APIKEY
VICE_MODEL_SOURCE_LABEL=DeepSeek official 4.1 Flash backup
MODEL_FALLBACK_ENABLED=true
AUXILIARY_MODEL=
DIRECT_MODEL_TIMEOUT_SECONDS=60
TEXT_MODEL_THINKING_DISABLED=true
```

The official `deepseek-flash` model is DeepSeek-V4.1-Flash. Populate its referenced
credential separately. With the auxiliary override empty, background extraction,
context summaries and nightly organization inherit the free primary. Do not leave
an official model-only auxiliary override pointing at the free gateway. Standard
text and native answering retain their existing official fallback; the nightly
organization worker keeps its existing deferred retry behavior on provider failure.

Clear conflicting legacy URL/key aliases and check per-group model selections,
direct-model overrides and the existing fallback before changing the primary.
Keep the answering agent's existing total time/token budgets. The thinking
override applies to both plain and native text calls, including fallback text;
it is appropriate only when every participating text provider accepts the field.
`reasoning.effort=none` in the gateway alone does not disable DeepSeek thinking.
It does not affect image/OCR requests.

The pre-send editor supports this configured relay route. It performs one
request, preserves the accepted draft on failure, and reports its outcome in
reply traces. If native answering already used the official backup, the editor
uses that same successful backup rather than retrying the failed free route.
The admin editor active flag describes configuration readiness, not a guarantee
of upstream availability.

Confirm the model is exposed, then make a bounded invented completion through
the actual bot client and resolved route. If tool answering is used, verify an
invented native tool response too. Only after successful generation should the
bot be restarted with the new route. Check `/health` and `/admin/api-status`;
the latter must identify the intended source and recent usable response.
No QQ test message is necessary.

The gateway may add upstream coding-tool definitions for protocol compatibility.
It does not execute those tools. Native bot tool execution stays in the existing
local tool registry.

## Quota failure and temporary recovery

Anonymous upstream limits can produce HTTP 429 `FreeUsageLimitError` with
`Retry-After`. During gateway cooldown, later calls may receive local HTTP 502.
Health may remain ready while its model catalog is stale or generation is
unavailable. Restarting the proxy does not replenish the upstream allowance.
Respect the supplied retry interval; do not treat one successful probe as a
long-term availability guarantee.

For a persistent incident, promote the already verified fallback route to primary
by swapping the model, provider, endpoint, credential reference and source label
together. Check effective direct/per-group routing again, restart only the bot,
and verify a usable response. Keep private backups and historical observations.
Swapping an official fallback forward uses that configured paid route; it does
not create free capacity.

Native tool sessions can fail over from a compatible relay **to an official
DeepSeek destination only**, under the existing fallback switch, distinct-route
check and remaining budgets. When the swapped fallback is anonymous OpenCode,
ordinary text can attempt it, but native answering cannot. The API table marks
this limitation. The monitor never broadens routing or triggers failover itself.

Restore free-primary routing only after a post-interval completion succeeds, or
after verifying a supported authenticated route with available quota. A browser
login alone does not configure the gateway's keys. Authenticated service may
require different model selection and billing. Never infer that an account key
makes the original free model continuously available.

## Verification and rollback

The [API dashboard guide](admin-dashboard.md#api-sources-and-availability) defines
freshness, response interpretation and cross-group aggregation. The optional
browser check runs entirely on invented loopback fixtures and uses ephemeral
ports and a temporary browser profile:

```bash
./venv/bin/python -m pytest tests/test_api_status.py tests/test_answer_agent.py tests/test_model_usage.py tests/test_text_thinking_override.py tests/test_text_transport_http.py -q
./venv/bin/python scripts/check-api-dashboard.py --chromium /path/to/chromium
```

The browser script requires `websockets` and Chromium. It disables the browser
sandbox for this isolated fixture process; use it only for the local test page.
Optional `--output-dir` saves screenshots and browser logs outside tracked files.

Rollback only the intended routing fields from the private pre-switch snapshot;
do not overwrite subsequent unrelated `.env` changes. Restart the bot and verify
its effective route. Stop/disable the gateway only when no selected route uses it.
Source rollback requires reverting matching client, monitor, dashboard and test
changes together. Added scalar ledger fields are backward-compatible, and the
historical usage database must not be deleted to clear failures.
