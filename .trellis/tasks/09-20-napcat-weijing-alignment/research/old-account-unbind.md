# Temporary old-account unbinding

The user requested temporarily removing old-account bindings and using the new
account for both AstrBot and the group bot. This is deployment configuration
maintenance, not a research-variable change.

Read-only checks found no old-account reference in the active environment,
WebUI settings, AstrBot main configuration or scanned supplemental JSON/YAML/text
configuration files. AstrBot has one enabled aiocqhttp reverse-WS platform; it
does not hardcode the previous account identity.

The old account's NapCat OneBot configuration still contained two enabled
reverse-WS clients. Both were changed to enable=false after copying the file to
an ignored mode-0700 old-account-unbind backup directory. Their definitions,
credentials, old account session data and chat data were preserved for recovery.
No service or container was restarted, and no test message was sent in this step.

Post-change checks confirmed both new-account clients enabled, startup account
and WebUI quick-login account matching the new identity, live OneBot identity
matching BOT_QQ, Hermes connected and online, one established AstrBot connection,
and proactive speech disabled. The old account cannot connect through these
disabled clients unless its configuration is deliberately re-enabled.

Rollback is restoring the private backed-up OneBot configuration. No source code
changed; no new unit-test, lint or long-term account survival claim is made.
No identifiers or credentials are included in this record.
