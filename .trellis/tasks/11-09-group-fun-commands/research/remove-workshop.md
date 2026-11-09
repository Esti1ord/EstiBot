# Retire the original meme workshop

## Goal and baseline

The user disliked the five original templates and explicitly requested their
removal, followed by research into chibi Hatsune Miku template-and-caption tools.
Baseline and rollback source: `9d1d2b5` (initial report/workshop implementation).
This is feature retirement, not a new behavioral experiment. Preserve daily
reports, their approved model use, scope, source checks and existing limits.

## Changes

Remove `/表情` and `/meme` parsing, meme job admission, attached/quoted-image and
avatar acquisition, all five renderers, their module import and template status.
Daily processing no longer branches into a meme path. Shared report typography,
history projection and scheduling ownership remain. Admin status now explicitly
lists only `/日报` and `/daily`. Update current operator docs and executable spec;
retain the initial implementation evidence unchanged.

## Verification and deployment

143 focused tests passed: daily unit/runtime, history queries, draw and speak.
Retained daily source/receipt tests formerly shared with meme delivery; added
negative retired-command coverage and invalid-kind admission checks. Compilation
and diff whitespace checks passed. Restarted the existing bridge. Local admin
state confirmed daily/model enabled for only the approved group, removed template
status, only daily aliases, and QQ online. No QQ test messages were sent.

No dependencies, framework, credentials or archive files were removed. Existing
unrelated workspace edits remain unstaged. Revert this retirement commit to
restore the earlier workshop only upon a new user instruction; normal rollback
can simply disable the shared feature group gate.

## Replacement research

Read public repository metadata, READMEs, file trees and relevant source through
GitHub's read-only APIs. No upstream executable code was run or installed.
TheOriginalAyaka/sekai-stickers contains 13 Miku templates, per-template text
position/size/angle/color, white outlines, line breaks and curved text. Fonts are
YurukaStd plus ShangShouFangTangTi. Its checked default selects Emu 13, so Miku
support must not be misrepresented as its current default. The README marks the
original app unmaintained.

sszzz830/Project_Sekai_Stickers_QQBot is an older Python/Pillow adaptation using
those images/fonts and text size, position, color, outline and rotation controls.
Its legacy font.getsize call and go-cqhttp application should not be installed as
a drop-in replacement for this current bridge. lgc-NB2Dev/nonebot-plugin-meme-stickers
is another PJSK-style pack/render implementation; any future adaptation should
reuse a suitable renderer/assets without replacing the current bot framework.

Replacement deployment is outside this turn's request: user asked to find the
matching tool. Code licensing and individual asset/font provenance should be
checked at implementation time. No replacement endpoint or command is enabled.
