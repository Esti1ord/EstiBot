# Searchable image observations

User-authorized image memory is distinct from style aggregates, trusted facts,
raw chat archives and the short-lived recognition cache. `image_memory.py` owns
private per-group SQLite observations; runtime never issues its SQL. This is an
explicit exception to storing no OCR in the raw chat archive: the archive still
contains no OCR, while the independent image-observation file contains only
bounded recognized text and provenance keys.

- Default off; `IMAGE_MEMORY_ENABLED` controls writes for all connected groups,
  independently of episodic group/learning scope. The native answer planner
  offers `search_images` independently of text-memory permissions. Historical
  searches retain fresh source eligibility; observations for actual image messages
  in the current frozen group conversation may also be reused directly in the
  image directory, without an episode assignment requirement.
- Snapshot actual image source messages, including quoted images; do not attribute
  another person's image to the requester. Missing provenance means skip storage.
- Save successful ordinary, delayed semantic and explicit deep results only.
  Preserve descriptions and question-scoped deep batches separately. OCR/inference
  is untrusted machine evidence, never a speaker's claim or an administrator fact.
- Defaults: 90 days, 10000 observations, 32 MiB logical UTF-8 content per group,
  6000 body characters and 1200 question characters. Writes transactionally prune
  old/over-cap entries. Reads always filter expired records. Duplicate writes do
  not refresh original creation time. SQLite may retain free pages; this is not
  a strict physical-file-size promise. No raw bytes, URLs or credentials.
- Parent/group directories private 0700, file 0600; reject symlink/multilink/unsafe
  owner/mode paths. Parameterized bounded SQL; database work runs off event loop.
- Fresh repository eligibility on every search suppresses removed/disabled sources
  and whole deep batches with any missing source. Do not cache search eligibility.
  This is immediate recall suppression, not immediate physical erasure; private
  observations expire and are physically pruned on subsequent writes.
- A read returns at most 8 observations / 8000 chars; planner's existing selected
  evidence budget remains authoritative. No image memory dump on every turn.
- Tests use temporary private stores; shared conftest forces the public switch off.
  Logs/admin contain fixed statuses and limits only, never image text or source keys.

Rollback: disable the switch; private stored text remains inaccessible until
explicitly re-enabled or separately removed by an authorized operator.

## Joint retrieval contract

### 1. Scope

Query-time join of existing image observations with verified source captions,
historical display names and bounded temporal context. No new recognition or
storage/schema migration. Existing image-memory and model-recall switches apply.

### 2. Signatures

`search_images` accepts `query`, `topic`, `speaker`, `days`, `hours`, `after`,
`before`, `order`. `ImageMemory.candidates(eligible, now)` returns eligible retained
rows. `image_memory_search.neighboring_sources` selects context;
`image_memory_search.render` filters, ranks and renders joined evidence.
`MemoryTools._read_sources` is the shared bounded digest-verified archive reader.

### 3. Contracts

- query/topic <=1200 chars; speaker <=80 chars; optional/empty means no filter.
- days is integer 0..36500; hours integer 0..876000. All time constraints intersect.
- after/before use inclusive Asia/Shanghai dates for images; history remains UTC.
  Planner receives local_date/local_timezone separately from its UTC date field.
- order is relevance (default) or recent. Relevance prioritizes image matches,
  captions, then contextual clues. Recency uses original source time, not OCR time.
- Up to 50000 current eligible source turns. Join only candidate image sources
  plus two eligible neighbors per side within 120s; never infer thread membership.
- A deep batch requires every owner eligible. Date and speaker must match the
  same original source, not different members or a neighboring commentator.
- Re-read eligibility each call; cached source metadata is intersected with it.
- Eight candidates / 8000 chars, budget shared with matching excerpts. Existing
  final planner evidence cap remains. No raw archive text copied to image storage.

### 4. Validation and errors

Invalid fields -> fixed explanatory error without retrieval. Missing metadata ->
visual-only search with incomplete-coverage warning; speaker filter cannot match
unknown name. Missing/expired/deleted sources -> no recall. Same names retain
separate group-local speaker aliases. Transport URLs/secrets never enter excerpts.

### 5. Cases

Good: image OCR lacks the topic word but a verified nearby turn provides the
requested clue, shown with its own author/time and uncertainty label.
Base: content-only query still works with no archive metadata.
Bad: label a neighboring speaker as uploader or treat neighboring text as OCR.

### 6. Tests

`tests/test_image_memory_search.py` covers real temporary archive joins, timezone
midnight, uploader/time conjunction, deletion after cache, duplicate nicknames,
isolation, unavailable metadata, ordering, invalid fields, model tool boundaries,
restart without DB rewrite, long excerpts and multi-candidate budgets. Retain
`test_image_memory.py`, `test_memory_tools.py` and OCR/reply-chain regression.

### 7. Wrong versus correct

Wrong: filter uploader by any nickname appearing near an image.
Correct: filter the image's verified original source name; render neighbors only
as separately attributed context. Do not create a persistent topic fact from it.
