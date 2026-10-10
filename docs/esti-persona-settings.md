# Administrator-owned Esti persona

The shared speech rules describe how to converse. Esti's character, preferences,
catchphrases and relationships belong to the administrator, not to automatic
prompt generation or the final editor.

- Global identity/persona: `qq_hermes_bridge/base_persona.md`, or the existing
  `BASE_PERSONA_FILE` override when configured. This existing file is kept intact
  until the user supplies revised content.
- Group-specific expression preferences: `groups/<group_id>/persona.md`, subject
  to the existing group directory/path configuration. Reuse the authenticated
  `/admin/persona/replace` operation when editing through the administrative API.
- Base and group files are read when building a turn. Editing them applies to
  subsequent turns; no model-personality generation or new style service is needed.
- Each direct transcript snapshots the configured base persona and the group
  preference actually retained in its prompt. The existing final editor receives
  that snapshot, even if the files change while the answer is being generated.

Write the desired character in ordinary Chinese: who Esti is in the group, how
it typically reacts, its preferred language/manner, and any explicitly intended
traits. Specify relationships separately and accurately; a style setting does
not verify private facts or identify alternate accounts. There is no required
personality template or fixed catchphrase.

The editor uses these settings to retain voice while focusing the existing draft.
It cannot add biographical facts, relationships or opinions missing from that
draft. Existing group-preference context is bounded at 1000 characters and may be
evicted under prompt-budget pressure; the editor mirrors that boundary rather
than receiving unseen material. This bound is on optional input context, not the
reply length. Technical explanations and code still retain necessary detail.
