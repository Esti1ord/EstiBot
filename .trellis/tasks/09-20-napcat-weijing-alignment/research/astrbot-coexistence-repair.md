# AstrBot coexistence repair

The migration replaced the OneBot network configuration with the reference
single-client template and omitted an existing independent AstrBot reverse WS
client. This was a migration regression: the scope inventory did not include all
consumers of the shared NapCat instance.

The private pre-migration archive contains the previous QQAGENT client. AstrBot
was still running on host networking and listening on port 6199. Its client was
restored from that archive, preserving its settings and using the new container's
host-gateway alias. A new private backup of the current OneBot config was taken
before the edit. NapCat was restarted and reused the logged-in session.

The deployment template now includes both independent reverse WS clients; future
configuration changes must inventory existing consumers and merge by connection
identity rather than replace the complete network object. The AstrBot client
retains its prior empty token and 1000 ms heartbeat/reconnect settings; the Hermes
client retains its separate authentication and 30000/5000 ms intervals.

Validation: AstrBot access logs record HTTP 101 for GET /ws; a persistent TCP
connection from the new NapCat container to the AstrBot listener is present.
Hermes authenticated transport status reports connected=true, online=true and
event_errors=0. Proactive speech remains disabled. No test messages were sent
and no LLM response was exercised, so this verifies transport recovery rather
than all AstrBot plugins/providers. The old config and original migration archive
are retained for rollback. No credentials or raw chat are recorded here.
