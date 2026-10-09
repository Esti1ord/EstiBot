# Account identity diagnosis and reference

2026-10-09. Local authorized inspection confirms a direct self-mention reply
misidentified the bot's own numeric account as an unknown person. Other outputs
confused two bot mentions with human alternate accounts and could not match
mentioned numeric IDs to history names. No raw chats, names, IDs or runtime prompts
are recorded here.

Baseline: 885e0e4. The active transcript path drops the alias-only self identity
section and assigns sequential recent member labels, while memory tools assign
unrelated sequential person/uploader labels. Current-message formatting removes
the sender's raw ID, drops own mentions from the extra-mentions field and may
retain numeric @ text. Thus account equality cannot be established consistently.

WeiJing reference fdca9715f31f11cae19c2ccbabec1d8da948d7c5: core/state.py
ChatMsg keeps user_id/is_bot and renders names; core/pipeline.py passes self_id
into segment parsing; legend describes @me as the bot; identity_rules distinguishes
accounts from names and real people, same-name stable marks and renamed history.
util.namesake_tag centralizes its namesake tag. Confirmed names/manual notes are
separate from model-impression prose in core/prompt.py. This is a source reference,
not a deployment benchmark.

Adaptation: retain platform IDs locally, render one group-scoped canonical label
from the existing episodic speaker HMAC key for direct/current/quote/history and
retrieved memory. Explicitly mark self by the platform self_id and retain its
configured aliases in transcript policy. Labels are data and never an automatic
real-person or alternate-account claim. Original recall summaries do not carry
subject-account ownership, so do not assign their subjects to source authors;
use verified search_history records when identity matters.

No new model calls or identity storage. Unavailable HMAC identity can fall back to
a deterministic group/ID hash for current context, with honest inability to join
unavailable memory. Account labels do not change group eligibility or deletion.
Fixed synthetic tests cover API events, names, quotes, duplicate names, same-ID
renames, memory filters, self/other bot and malicious name text. Live history is
not sent to providers for evaluation and no QQ test messages are sent.
