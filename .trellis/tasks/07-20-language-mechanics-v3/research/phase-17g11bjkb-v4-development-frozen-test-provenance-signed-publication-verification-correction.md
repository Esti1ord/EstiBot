# Phase-17G11BJKB V4 development frozen-test provenance signed-publication verification correction

## Correction decision and committed interval

Committed G11BJKA fails G11BJJ because an unsigned G11BN is internally
consistent but forgeable after restart. G11BJKB is a new standalone pre-content
correction. It is not an anchor, does not claim passage, and grants no runtime or
eligible authority.

```text
G11BJJ failed correction commit = 764eb9edfaf7015fbe8812f782ff85f20e1d9eec
G11BJJ document Git blob = 6b8aecf983b222e85550a304c379fa1dff7381c9

G11BJKA fail-closed independent-check commit =
  5846d583369cdc3d4f22050667fe4593262138c9
G11BJKA parent = 764eb9edfaf7015fbe8812f782ff85f20e1d9eec
G11BJKA document Git blob = a67889b21c9cb0f2ccd1c63d996b954cef8cc810
G11BJKA changed paths = exactly one added G11BJKA research document
```

```text
G11BJKA decision = fail closed
G11BJKB status = draft correction
implementation/runtime/downstream/eligible authority = false
```

## Goal, hypothesis, and scope

Goal:

```text
make committed G11BN a one-time Ed25519-authorized durable attestation whose
historical publication claims cannot be forged by an arbitrary one-path child
```

Hypothesis:

```text
a pre-claim grant-bound public key, an ephemeral private key held only by the
same literal publisher, an exact signed payload, and independently recomputable
G11BM semantics distinguish authentic publication history from public-field
self-consistency
```

This interval is documentation-only. It reads committed protocol records and
Git documentation identities only. It does not execute owner, launcher,
bootstrap, OpenSSL, Git publication, tests, or eligible fixed access.

## Correction 1: one-time Ed25519 authority exists before claim

After exact G11BK commit verification and before attempt claim creation, the
same literal parent/operator performs publication-directory capture, validates
the frozen cryptographic runner, and creates exactly one Ed25519 keypair. It
uses only the pinned executable path:

```text
/usr/bin/openssl
```

The post-commit grant freezes and binds the executable's nofollow regular-file
identity, complete SHA-256, exact `openssl version` result, supported Ed25519
capability, exact argv vectors, minimal environment, cwd, umask, fd map, timeout,
wait/reap, output caps, and failure mapping. Each OpenSSL child uses the inherited
fixed bounded runner and must be terminally reaped before its result or any
repository state is consumed. Binary identity, version, command, environment,
fd, timeout, signal, nonzero, malformed-output, or capability mismatch stops
before claim.

The four frozen operation shapes are key generation, public-SPKI extraction,
raw Ed25519 signing, and raw Ed25519 verification. Private-key output is directed
by an inherited fixed fd to an anonymous memfd; serialized private bytes are
never a pathname-backed file, argv value, environment value, captured stdout,
diagnostic, log, document, or Git object. A `/proc/self/fd/N` token may identify
the already-open fixed fd to OpenSSL, but no private bytes occur in the token.

The private memfd is created with close-on-exec and no filesystem link. Only the
specific keygen/extract/sign OpenSSL child receives its deliberate fixed-fd
alias. Bootstrap, worker, launcher, Git, and unrelated children never inherit
it. The literal parent retains it only from successful key generation through
G11BN signing. After signing, it best-effort cleanses mutable private-key staging
buffers and any writable memfd range, then closes every private-key fd
immediately. An immutable/sealing condition that prevents overwrite does not
permit reopening or persistence; the fd is still closed immediately. No private
key recovery exists, so a crash before signed G11BN publication leaves G11BM
permanently unverified.

Public key output is exact DER SubjectPublicKeyInfo for Ed25519. It is bounded,
strictly parsed as the Ed25519 SPKI algorithm with no trailing bytes, encoded as
unpadded base64url ASCII, and hashed as SHA-256 over the DER bytes:

```text
publication_signing_public_key_spki_b64url
publication_signing_public_key_sha256
```

The digest is lowercase 64-hex. Base64url decode must reproduce the exact DER
and digest; padded, noncanonical, alternate-alphabet, whitespace, duplicate, or
oversized encodings stop.

The grant contains the public SPKI encoding and digest. The digest is inserted
into attempt-ID NUL framing immediately after the publication-directory digest
and before component-freeze identities. The prefork claim and process line one
carry the exact same digest. Durable claim publication therefore commits the
authorized digest before any G11BM or G11BN content is authored. Any mismatch
between grant, attempt, claim, process line one, or later G11BN stops.

## Correction 2: safe post-commit grant placeholders and exact insertion

The reviewed G11BK template contains exactly one occurrence of each complete
ASCII placeholder:

```text
ACTUAL_PUBLICATION_DIRECTORY_IDENTITIES_B64URL
ACTUAL_PUBLICATION_DIRECTORY_IDENTITIES_SHA256
ACTUAL_PUBLICATION_SIGNING_PUBLIC_KEY_SPKI_B64URL
ACTUAL_PUBLICATION_SIGNING_PUBLIC_KEY_SHA256
```

Every placeholder occurs inside an exact reviewed ASCII bytes-literal value
context, never executable source fragments, shell syntax, Python expressions,
format strings, argv construction, or unquoted data. Replacement alphabets are
strictly `[A-Za-z0-9_-]` for unpadded base64url and `[0-9a-f]` for SHA-256, so
quotes, backslashes, braces, whitespace, control bytes, code, and shell tokens
cannot enter the template.

The operator canonical-encodes the exact ordered publication-directory map to
compact UTF-8 JSON data bytes with no LF and a 65,536-byte cap. It substitutes
unpadded base64url of those bytes plus their lowercase SHA-256. The literal
parent decodes once, rejects cap+1, verifies canonical re-encoding, exact map
schema/order/types, and digest equality, and only then constructs the in-memory
grant map. Raw JSON is never textually inserted into shell or Python source.

Relative to the inherited grant root, the exact adjacent key segment is:

```text
attempt_id
publication_directory_identities
publication_directory_identities_sha256
publication_signing_public_key_spki_b64url
publication_signing_public_key_sha256
openssl_identity
pure_owner_identities
```

Thus the directory map and digest are immediately after `attempt_id`; the public
key encoding/digest and frozen OpenSSL identity immediately follow them; the
entire segment immediately precedes inherited `pure_owner_identities`. No other
root key is inserted, reordered, or omitted. Post-substitution complete template
bytes, length, SHA-256, and exact one-occurrence removal are recomputed before
claim. The same directory and public-key digests enter the frozen attempt frame,
claim, and process projection. Decode, cap, digest, order, placement, occurrence,
or post-substitution template mismatch stops before claim.

## Correction 3: exact signed G11BN schema

G11BN remains the exclusive post-publication verification endpoint at:

```text
.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bn-v4-development-frozen-test-provenance-post-publication-verification.md
```

Its schema becomes
`phase-17g11-v2-signed-post-publication-verification-record-v1`, version 1, with
exact root key order:

```text
schema
schema_version
status
protocol_identifier
attempt_id
attempt_evidence_commit
g11bk_commit
g11bk_document_blob
publication_directory_identities_sha256
claim_sha256
g11bl_commit_or_none
g11bm_parent_commit
g11bm_commit
g11bm_document_blob
expected_g11bm_blob
expected_blob_equal
semantic_payload_sha256
publication_checks
publication_checks_sha256
publication_signing_public_key_spki_b64url
publication_signing_public_key_sha256
signed_payload_sha256
signature_algorithm
ed25519_signature_b64url
limitations
limitations_sha256
```

Status is exact `publication_verified`; `signature_algorithm` is exact
`Ed25519`. Commits/blobs are lowercase 40-hex, SHA values lowercase 64-hex,
attempt ID lowercase 64-hex, equality exact bool True, and
`g11bl_commit_or_none` is either lowercase 40-hex or exact ASCII token `None` as
selected by the inherited branch table. SPKI and signature are canonical
unpadded base64url. Decoded Ed25519 signature is exactly 64 bytes.

`publication_checks` retains the G11BJJ exact ordered keys and types. Its compact
canonical JSON data bytes are UTF-8 with no LF and are independently SHA-256
hashed into `publication_checks_sha256`. The historical check values are signed
attestations. They are not mislabeled as facts recoverable from a later Git
snapshot.

`limitations_sha256` is SHA-256 over the canonical JSON data bytes of the exact
schema-valid `limitations` value. The value must round-trip through the one
protocol canonical encoder and match its digest; alternate ordering, encoding,
type, or semantically similar text is rejected.

G11BN still contains no G11BN commit identity. The signature binds the complete
precommit verification payload and G11BM chain, not the later commit that stores
the signature.

## Correction 4: domain-separated signature payload

Exact signature domain bytes are:

```text
qq-hermes\x00phase-17g11bn\x00signed-publication-verification-v1\x00
```

After that fixed domain, fields are appended in this exact order:

```text
schema
schema_version
status
protocol_identifier
attempt_id
attempt_evidence_commit
g11bk_commit
g11bk_document_blob
publication_directory_identities_sha256
claim_sha256
publication_signing_public_key_sha256
g11bl_commit_or_none
g11bm_parent_commit
g11bm_commit
g11bm_document_blob
expected_g11bm_blob
expected_blob_equal
semantic_payload_sha256
publication_checks_sha256
signature_algorithm
limitations_sha256
```

Each field uses the exact frame:

```text
u16be(len(field_name_ascii)) || field_name_ascii ||
u64be(len(value_ascii)) || value_ascii
```

Field names and values are strict ASCII; lengths are byte lengths. No LF,
terminator, implicit Unicode normalization, host integer text, map iteration,
or optional omission participates. Schema is exact
`phase-17g11-v2-signed-post-publication-verification-record-v1`, schema version
is exact ASCII `1`, status is exact `publication_verified`, expected equality
is exact lowercase ASCII `true`, signature algorithm is exact `Ed25519`, and
the absent G11BL value is exact four-byte ASCII `None`. The signed payload is
the domain plus the twenty-one frames in that order and is capped at 16,384
bytes.

`signed_payload_sha256` is SHA-256 over those exact bytes. The Ed25519 signature
is over those same bytes, not their hex digest. Only `signed_payload_sha256` and
`ed25519_signature_b64url` are excluded to avoid recursion. The public SPKI bytes
are covered through their signed digest; `publication_checks` and `limitations`
are covered through their signed canonical digests. Schema literal/version,
status, expected equality, signature algorithm, and every authority-bearing
identity are signed directly.

Consequently every non-signature G11BN field is closed: the signature and
`signed_payload_sha256` are verified derivatives; SPKI bytes are bound by their
signed digest; checks and limitations values are bound by their signed canonical
digests; every remaining scalar or chain identity is a direct signed frame.

The same literal parent that retains the private memfd constructs the frozen
payload, validates its hash, invokes the pinned OpenSSL signer once, validates
the exact 64-byte signature encoding, then destroys private-key capability as
described above. Any sign child reap/status/output/length mismatch stops and
cannot be recovered after crash.

## Correction 5: self-contained G11BM semantic payload

Every G11BM document uses one frozen machine wrapper. Exact marker/fence bytes
are:

````text
prefix = b"<!-- G11BM_MACHINE_RECORD_V1:START -->\n```json\n"
suffix = b"\n```\n<!-- G11BM_MACHINE_RECORD_V1:END -->\n"
````

Between prefix and suffix is exactly one line containing the complete G11BM
runtime root as compact canonical JSON. The JSON data has no LF or CR, and the
suffix LF is wrapper framing rather than semantic data. The entire committed
G11BM document is capped at 1,048,576 bytes; readers perform a cap+1 bounded read
and reject overflow or truncation.

Extraction requires exactly one start marker, one `json` opening fence, one
closing fence, and one end marker in exact order. Missing, duplicated, nested,
case-changed, whitespace-changed, CRLF, trailing bytes inside the fence, extra
JSON line, duplicate key, invalid UTF-8, noncanonical escape, float, unsupported
type, schema/order/type mismatch, or re-encoding difference stops. Narrative
Markdown outside the exact wrapper is not hashed and cannot change extraction.

The semantic object is the entire exact ordered G11BM runtime dict, including
its schema, version, status/failure, attempt/evidence bindings, branch/runtime
evidence projections, limitations, and exact optional values. JSON null is the
only encoding of runtime `None`; booleans are JSON booleans and never ints.
Canonicalization reuses the one full-protocol encoder with exact arguments
`ensure_ascii=True`, `allow_nan=False`, `separators=(',', ':')`, and
`sort_keys=False`. Dicts use exact schema insertion order; output is ASCII and
therefore exact UTF-8 bytes, contains no insignificant whitespace or LF, and
rejects subclasses, duplicate keys, floats/NaN/infinity, or out-of-domain
values. No alternate JSON encoder or escaping policy is permitted.

`semantic_payload_sha256` is SHA-256 over the exact canonical JSON data bytes
between the fences. It excludes all Markdown wrapper/narrative bytes and all
G11BN fields. Because the extracted line must equal canonical re-encoding, the
committed document supplies one unique digest input. G11BN signs that digest;
postcrash verification repeats extraction, schema validation, canonical
re-encoding, and hashing from the committed G11BM blob.

## Correction 6: historical checks are signed; current facts are rechecked

The following G11BN `publication_checks` remain historical observations of the
same live publisher and are accepted after restart only because the authorized
private key signed their canonical digest:

```text
git_commit_child_terminally_reaped
git_commit_wifexited
git_commit_exit_code
locks_absent
head_stable_across_verification
worktree_consistent
```

Exact schema still requires all booleans True and exit code exact non-bool int
0. A restart verifier does not claim to reconstruct the historical wait or lock
instant.

Facts derivable from committed objects are never accepted merely because the
signed dict says True. The verifier independently rechecks exact G11BN parent,
one-path change, committed path/blob, exact G11BM parent/tree blob, expected blob
equality, G11BL-or-None branch, G11BK/G11BL/G11BM ancestry, claim/evidence
digest, attempt ID, protocol, directory digest/identities, and current clean
verification snapshot under the inherited reaped-Git/lock/stable-HEAD rules.
Signed historical claims and recomputed committed facts must both pass.

## Correction 7: fresh publication, lost status, and crash boundary

Fresh G11BN publication inherits G11BJJ's absent-path O_EXCL 0600 write/fsync,
fchmod0400, mode-fsync, parent-fsync, close, exact one-path stage/blob/mode
verification, terminally reaped Git child, lock checks, and stable HEAD. The
publisher precomputes exact G11BN bytes/blob before publication.

Lost G11BN commit status may be reused only in the same continuous publisher
with the terminally reaped original Git child and retained exact expected G11BN
bytes/blob. Exact direct parent/path/blob and stable repository checks are
required; no second commit is issued.

Postcrash/new invocation with HEAD exact G11BM and an existing uncommitted G11BN
path stops without reading, repairing, recovering, deleting, or recreating it.
Because the private key is gone, a bare G11BM can never be upgraded after a
crash.

An already committed exact one-path G11BN child is different: downstream may
verify it after restart without live memory, expected G11BN bytes, or private
key. G11BN is durable because its signature is checked against authority made
durable in the earlier committed claim; it does not sign or predict its own
commit.

## Correction 8: postcrash committed-G11BN verifier

The downstream verifier performs the following fail-closed sequence:

1. terminally reap every Git/OpenSSL child before consuming its status or
   inspecting further repository state;
2. require exact committed one-path G11BN child of exact G11BM and exact fixed
   endpoint path;
3. cap/read the committed G11BN blob, validate exact schema/order/types,
   canonical base64url, canonical checks and limitations digests, and no
   own-commit field;
4. resolve the committed claim projection from the authenticated G11BL/G11BM
   branch, obtain its authorized public-key digest, and require equality with
   G11BN and with attempt/process projections;
5. decode G11BN SPKI DER, strictly validate Ed25519 SPKI, recompute its digest,
   and require exact claim/grant/G11BN digest equality;
6. revalidate the pinned `/usr/bin/openssl` binary SHA/version/runner identity,
   reconstruct all twenty-one signed frames including exact schema/version/status,
   expected equality, algorithm, and limitations digest, recompute
   `signed_payload_sha256`, and require OpenSSL Ed25519 verification success;
7. independently extract and hash the committed G11BM machine wrapper, then
   require semantic digest equality;
8. independently verify G11BN parent/path/blob, G11BM commit/tree blob,
   `expected_g11bm_blob == g11bm_document_blob`, G11BL/G11BK ancestry, claim and
   attempt bindings, directory map/digest/current identities, canonical
   publication-checks body/digest, canonical limitations value/digest,
   index/lock/HEAD stability, and exact endpoint tokens.

Wrong/malformed key, wrong algorithm, signature failure, wrong signature length,
noncanonical base64url, signed-payload mutation, schema/version/status/equality/
algorithm mutation, blob or semantic-digest mutation, checks-body/digest or
limitations-value/digest mutation, wrong claim/key digest, ancestry/attempt/
path/directory mismatch, OpenSSL identity mismatch, child reap failure, or any
parser ambiguity quarantines the chain and stops downstream. No fallback
verifier, unsigned compatibility mode, or second verification document is
allowed.

This closes the G11BJKA forgery: an arbitrary author can recompute public fields
but cannot produce a signature under the one-time private key whose public
digest was committed by the literal publisher before G11BM/G11BN authorship.

## Correction 9: superseding component topology

The exact successor topology is:

| phase | direct parent | exact changed paths |
| --- | --- | --- |
| G11BJKB signed-publication correction | G11BJKA | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkb-v4-development-frozen-test-provenance-signed-publication-verification-correction.md` only |
| G11BJKC independent check | G11BJKB | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkc-v4-development-frozen-test-provenance-signed-publication-verification-independent-check.md` only |
| G11BJKD correction anchor | G11BJKC, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkd-v4-development-frozen-test-provenance-signed-publication-verification-anchor.md` only |
| G11BJKE bootstrap implementation | G11BJKD | `qq_hermes_bridge/language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `tests/test_language_mechanics_v4_frozen_test_provenance_bootstrap.py`; `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjke-v4-development-frozen-test-provenance-bootstrap-owner-implementation.md` |
| G11BJKF implementation check | G11BJKE | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkf-v4-development-frozen-test-provenance-bootstrap-owner-implementation-independent-check.md` only |
| G11BJKG implementation anchor | G11BJKF, only if pass | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkg-v4-development-frozen-test-provenance-bootstrap-owner-implementation-anchor.md` only |
| G11BJKH source/test freeze | G11BJKG | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjkh-v4-development-frozen-test-provenance-bootstrap-owner-source-test-freeze.md` only; source/test unchanged |
| G11BJKI freeze check | G11BJKH | `.trellis/tasks/07-20-language-mechanics-v3/research/phase-17g11bjki-v4-development-frozen-test-provenance-bootstrap-owner-freeze-independent-check.md` only; source/test unchanged |

G11BK remains the preflight/literal-grant endpoint; G11BL is runtime artifact
evidence, G11BM runtime result/failure, and G11BN signed post-publication
verification. Exact tokens and full paths are compared, never prefixes.

## Independent test requirements

Future independent invented tests must cover at least:

- pinned OpenSSL path/SHA/version/capability/argv/environment/cwd/umask/fd/
  timeout/reap identity and every mismatch/failure branch;
- one-time Ed25519 key generation, DER SPKI extraction, sign/verify, wrong key,
  forged key, signature mutation, wrong algorithm, length/base64 mutation, and
  signed-field/order/framing/domain mutants;
- private memfd only, fixed deliberate inheritance, no filesystem/argv/env/
  stdout/log/Git leakage, no bootstrap/Git inheritance, immediate best-effort
  cleanse/close, and crash-without-key no-recovery behavior;
- claim/grant/attempt/process public-key digest binding and proof that an
  arbitrary author cannot lift bare-G11BM quarantine;
- exact G11BN schema/order/types, schema/version/status/equality/algorithm signed
  frames, canonical checks and limitations body/digest binding, the two recursive
  signature exclusions, fresh one-path publication, same-live lost-status reuse,
  and terminal-reap gates;
- committed signed G11BN postcrash downstream verification without live memory,
  plus unsigned, forged schema/version/status/equality/algorithm/blob/semantic
  digest/checks/limitations/ancestry/attempt/directory/key/signature rejection;
- exact G11BM wrapper markers/fences, cap and cap+1, the single protocol encoder
  argument set, ASCII-as-UTF-8 canonical JSON,
  duplicate fence/key/block, CRLF, extra-line/trailing-data, None/null/order/type,
  extraction, re-encoding, included-root, and G11BN-field exclusion mutants;
- directory and public-key base64url placeholder occurrence/context/alphabet,
  decode/cap/digest/map/order/adjacent-key insertion/template-digest rules, with
  quote/backslash/brace/newline/shell/Python/code-injection attempts;
- distinction between signed historical publication checks and independently
  recomputed parent/path/tree/blob/ancestry/claim/directory facts;
- inherited unsafe receipt, process/claim, fd, Git publication, endpoint,
  exact-token, privacy, and all G11BJKC-I topology mutants.

Tests must prove no repository inspection before child reap, no unsigned G11BN
authority, no key substitution, no semantic parser ambiguity, no raw dynamic
JSON injection, no private-key persistence/leak, no postcrash G11BN creation,
and no eligible access. Production helpers remain forbidden as expected oracles.

## Privacy, safety, observability, and rollback

Committed records may contain only the public SPKI DER base64url, public-key
digest, signature, signed/check/semantic digests, public commit/blob identities,
bounded booleans, sanitized limitations, and inherited public protocol tokens.
They contain no private key, private-key fd/path, memfd name, raw OpenSSL output,
pid/raw wait status, device/inode, eligible content, prompt, URL, secret, search
evidence, model output, raw chat content, or private identifier.

Failure observability uses content-free stage/reason tokens only. Cryptographic
stderr is bounded and sanitized; it never enters Git. Any uncertainty is a stop,
not a retry with a new key or an unsigned downgrade. The private key exists only
inside the single authorized live attempt and is destroyed before downstream
selection.

While uncommitted, rollback is deletion of this one G11BJKB document. Its commit
and document blob are unavailable until an authorized documentation commit and
are not prewritten. G11BJKA remains committed fail-closed evidence.

Observed G11BJKB documentation accounting:

```text
eligible fixed content/new metadata queries = 0 / 0
source/test reads = 0 / 0
owner/launcher/bootstrap/OpenSSL execution = 0 / 0 / 0 / 0
pytest/compile/coverage = 0 / 0 / 0
artifact/fixed-input operations = 0 / 0
context/spec operations = 0 / 0
stage/commit operations = 0 / 0
network/model/runtime/QQ operations = 0 / 0 / 0 / 0
source/test modifications = 0 / 0
```

## Known limitations and next gate

This correction specifies a protocol; it does not demonstrate that the frozen
OpenSSL version, future implementation, semantic parser, signing runner, or
tests pass. Ed25519 authenticates possession of the one-time private key under
the fixed same-literal-operator trust model; it does not defend against a
compromised operator before claim. Historical publication checks remain signed
attestations rather than retrospectively observable facts.

Next gate:

```text
authorized after a G11BJKB documentation commit = G11BJKC independent correction check only
G11BJKB passing decision = not claimed
G11BJKD correction anchor = unauthorized pending passing G11BJKC
G11BJKE bootstrap implementation = unauthorized
G11BK/G11BL/G11BM/G11BN runtime and eligible fixed access = unauthorized
old G11 success and G12 = unauthorized
```

No implementation may let unsigned or wrong-key G11BN lift bare-G11BM
quarantine, persist/recover the private key, sign an ambiguous payload, trust
historical booleans without signature, skip independently recomputable Git/
semantic checks, inject raw directory JSON into executable context, create
G11BN after a crash gap, or advance beyond the exact signed G11BN endpoint.
