# Chinese-only voice for proactive interjections

The user requested only a language change: when the bot proactively interjects
using voice, it must not choose Japanese. Preserve all other behavior.

Scope is the existing unified `ambient` entry marker. The speak tool's
request-local schema advertises Chinese only, and host submission validates the
same schema before queueing. Omitted language remains Chinese. A copied schema
keeps concurrent ordinary requests bilingual. Real @, name and reply-to-bot
entries retain Japanese voice and translation support. No automatic translation,
text relabeling, new provider call, keyword filter or global persona change.

160 relevant tests passed in 13.62 seconds across test_speak_tool,
test_voice_all_groups, test_atmosphere_unified and test_voice_output, using the
deployment SQLite preload. Main-model integration asserts both the offered enum
and the queued script; boundary tests verify rejected proactive Japanese, default
Chinese and preserved Japanese for all direct invitation types. An initial
extended fixture retained Japanese retry arguments in the new Chinese case;
updating that retry to the case's actual arguments fixed the test. Compilation
and scoped whitespace checks passed. All synthesis/model/QQ I/O was mocked.

No runtime source text or identifiers are retained. This verifies mechanics,
not human listening quality. Roll back the scoped commit and restart to restore
the prior bilingual proactive voice option; no configuration migration exists.
