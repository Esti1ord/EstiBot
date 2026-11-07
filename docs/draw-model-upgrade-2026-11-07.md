# Image generation model upgrade — 2026-11-07

The user requested the newest drawing model on the existing channel. Its
authenticated catalog lists the `gpt-image-2.5` family alongside `gpt-image-2`.
Select the unsuffixed `gpt-image-2.5` alias; the catalog provides no evidence that
the `sunburst` or `flare` variants are newer. Identical catalog timestamps do not
establish release order or certify an upstream identity.

## Change and boundaries

Only `DRAW_MODEL` in the private deployment environment changes from
`gpt-image-2` to `gpt-image-2.5`. The source default remains unchanged. The URL,
credential reference, five-second preparation budget, 90-second generation
budget, per-group single active job and no-waiting policy remain intact.
Command and model-tool requests share the new model automatically. `/stat`
reads the same runtime route. No changes to chat or image recognition are needed.

## Compatibility check

One real call used `image_generation.Client.generate()` on the configured image
channel, with the existing request: `n=1`, `size=1024x1024`, `quality=low`,
`output_format=png`, and the existing 90-second deadline. The invented prompt
requested a red ceramic mug on the left and a small green potted plant on the
right, on a pale blue tabletop, in a simple flat illustration without text.
No group data was used and no image was sent to QQ.

Result: valid PNG, **1254×1254**, **1,038,378 bytes**, **21,218 ms**. The existing
decoder verified and re-encoded the pixels; actual dimensions need not equal
the requested dimensions. Visual inspection confirmed the requested objects,
colors and arrangement. The private image and content-safe metrics are retained
under ignored `logs/`.

One sample demonstrates compatibility and availability at that moment, not a
quality comparison, latency guarantee or price estimate. No retries or variants
were used to replace a failed result.

```bash
venv/bin/python -m pytest -q tests/test_draw_command.py tests/test_draw_context.py tests/test_draw_group_tools.py
```

Result: **81 passed**. Existing coverage includes image validation, preparation,
command/tool admission and per-group ownership. No runtime code change or new
test mirroring the model configuration was necessary.

## Deployment and rollback

Reply and drawing owners were idle before restarting `qq-bot.service`.
After restart, `/health` returned 200, the live `image_generation` route reported
`gpt-image-2.5`, and OneBot reported connected and online. Chat and deep-vision
routes remained `gpt-6.1-sol` and `gpt-6.1-terra` respectively; ordinary vision
remained `deepseek-flash`. Drawing stayed enabled; private and proactive speech
stayed disabled.

For rollback, restore only `DRAW_MODEL=gpt-image-2` and restart after checking
active work. The private field-only backup is retained under ignored `logs/`.
Do not overwrite other newer environment settings, including the preceding
deep-vision upgrade.
