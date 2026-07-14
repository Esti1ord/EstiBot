# Group-chat style administrator controls

Phase 9 adds a content-safe operations layer over the existing group, user,
session, and feedback style system. It does not add a conversation browser or a
second profile store.

## Safe workflow

1. Open the local administrator page or authenticate with the existing bridge
   token.
2. Select an allowed group and refresh the style summary. The page shows only
   schema/migration state, effective modes, aggregate counts, abstract allowlisted
   features, confidence/freshness bands, persona metadata, and fixed audit enums.
3. Use synthetic preview text to inspect the resolved ReplyBrief and abstract
   style categories. Preview does not send a message, call a model or search
   provider, update session rhythm, learn the input, register feedback, or return
   a prompt/generated reply.
4. Pin, weaken, or disable only an existing abstract feature/value. Disable takes
   precedence over pin, and weaken cannot create a feature.
5. User preference controls accept a transient administrator-provided user
   identifier. Runtime immediately derives the existing group-scoped opaque key;
   neither the identifier nor the key is returned by the route.
6. Export a versioned non-content snapshot before larger changes. Restore accepts
   only the exact typed export and can resolve its export-local user slots only in
   the same group repository.
7. Replace or reset stable persona separately. Persona text is atomically written
   with private permissions and never enters learned-style storage, export, audit,
   preview diagnostics, or summaries.

## Precedence and rollback

The effective order remains:

```text
hard invariant/current request
  > administrator disable
  > administrator pin or explicit preference
  > qualified learned user/group preference
  > neutral default
```

Group automatic learning, one user profile, feedback aggregates, session rhythm,
and all learned state have distinct reset scopes. Stable persona is never removed
by learned-state reset. Group/user/feedback modes can be returned independently to
`observe` or `disabled`; compiler preview supports `social_v2`, `envelope`, and
`legacy` rollback composition.

## Privacy and failure behavior

- No admin response includes stored messages, generated replies, prompts, topic,
  search evidence, persona text, nickname, identifiers, opaque runtime keys,
  credentials, URLs, paths, SQL, or exception text.
- Audit rows contain only fixed action/target/result/authorization enums,
  booleans, bounded deltas, sequence, and a coarse day bucket.
- Operations serialize per group and run in bounded workers. A timed-out worker
  remains counted until the underlying operation actually finishes.
- Cache invalidation happens only after durable success and affects only the
  changed group or user.
- Every rejected HTTP contract returns a fixed content-safe error; administrator
  input is not echoed in validation output.
