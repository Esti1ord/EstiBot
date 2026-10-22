# Phase 6A.2: invalid empty image query branches

Entry matches('unrelated', 'foo OR ') and the exclusion '-' could return true
through all([]). Empty query is intentionally valid bounded browsing. Reject
empty OR branches and branches containing only operators/exclusion markers;
retain literal AND/OR/exclusion syntax. This matcher serves image retrieval;
modern history query parsing is not replaced.

Cases cover trailing/leading/repeated OR, standalone OR/-/AND (both cases), empty
browse, valid conjunction/disjunction and negative terms. Together with memory
tools and the other stage cases, 105 tests pass. No extra model/search calls or
cross-group visibility. Rollback image-query.patch (memory_tools.py and its test).
