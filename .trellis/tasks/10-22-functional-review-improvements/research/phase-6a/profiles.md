# Phase 6A.1: exact profile identity

Entry account lookup used substring matches against profile headings or the whole
body, and nickname fallback searched all prose. Exact synthetic account 123
incorrectly matched 12345; nickname 月 pulled 三月 and prose references.
Match complete numeric accounts only in the heading or explicit QQ/QQ号/账号
fields. Prefer account matches before exact declared nickname fallback. Query
aliases remain usable in ordinary longer CJK questions; single-character names
need a separate token, and ASCII/numeric names have ASCII token boundaries.
Actual @ segments use their exact account. Background keyword relevance remains
separate from identity selection and is unchanged.

New direct identity tests and existing runtime/profile suites pass within the
105-test stage set. Test target must be 975688631 for old profile fixtures to
use their explicitly overridden legacy owner files; TARGET_GROUP_ID=101 caused
six retained baseline environment failures, not a product regression. No live
profile files, network calls or deployment. Rollback profiles.py plus its new
test using profiles.patch or the aggregate stage patch.
