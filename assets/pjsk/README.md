# Pinned PJSK / Miku resources

These are unmodified upstream images and fonts used for local personal-group
sticker composition, not AI-generated character assets. No runtime downloads.

- Images and original layout metadata: [TheOriginalAyaka/sekai-stickers](https://github.com/TheOriginalAyaka/sekai-stickers), tree `49189d2e63ed715df5de053261f3bc09d9e817f2`.
- TTF font files: [sszzz830/Project_Sekai_Stickers_QQBot](https://github.com/sszzz830/Project_Sekai_Stickers_QQBot), tree `6c8c8a74a73abead25dcd45f2cc4487e46d3a66a`.
- Upstream credits identify the original stickers as Project SEKAI material,
  shared by the community and cropped by Modder4869. Character artwork remains
  subject to its original rights; repository code licenses do not relicense it.
- Fonts are `YurukaStd.ttf` and `ShangShouFangTangTi.ttf`, byte-identical to the
  upstream copies, with original internal font names/copyright metadata intact.
  They are not claimed to be covered by the repository's MIT code license.
- The two upstream repository license texts are retained verbatim alongside the
  assets. No upstream Python/JavaScript implementation was copied into the bridge.

`manifest.json` records each original path, repository/tree, Git blob SHA-1 and
SHA-256. Its font `charset` is the cmap coverage reported by `fc-query`, used for
Japanese-first/Chinese-fallback selection and explicit missing-glyph errors.
Tests verify every byte against both hashes. Runtime verifies templates at read
and fonts once before caching; arbitrary user paths are never accepted.

Local IDs 01–13 are permanent and explicitly map to upstream Miku images
01, 02, 03, 04, 06, 07, 08, 09, 11, 12, 13, 14, 16. Their Chinese names describe
visible poses. Do not renumber them when adding assets. New templates must append
IDs, record exact provenance, keep asset notices, and pass layout/preview tests.
