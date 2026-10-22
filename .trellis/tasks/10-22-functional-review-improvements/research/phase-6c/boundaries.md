# Production and research boundaries after the review

- Deployment entry: bridge.py exec shim -> runtime.py FastAPI app and compatibility
  globals. Focused production owners include context_store, transcript_prompt,
  reply_queue, model/native transport, search stack/providers/page_fetch, media
  acquisition/preprocessing, fact and episodic repositories/coordinators.
- Opt-in runtime shadow: imported participation/social/language/OCR shadow owners
  observe the existing typed signals behind current gates. Default-off or a static
  import alone is not grounds for deletion. Runtime import closure can include
  dormant instrumentation without making every experimental CLI production code.
- Offline evaluation: *_study, *_fixture, *_benchmark, *_gate and explicit command
  modules have separate test/CLI users. Some gates also read safe runtime records.
  Inspect actual call sites before moving or deleting them; filename is not proof.
- Frozen evidence: docs/research and .trellis/tasks/**/research plus locked source
  constants/receipts are research audit data. Existing failed gates and historical
  source hashes remain intact. Task archive entry is .trellis/tasks/archive/;
  active improvement evidence stays with this task. No speculative cleanup of
  branches/worktrees, hash updates or historical artifacts is included.

Current extraction is restricted to one pure transcript-history projection.
Future extractions require independent compatibility tests and their own record;
they must not substitute for the authorized functional fixes.
