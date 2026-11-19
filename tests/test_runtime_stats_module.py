from qq_hermes_bridge import dialogue_planner_shadow, runtime_stats


def test_safe_event_record_excludes_raw_message_and_sender_names():
    event = {
        "post_type": "message",
        "message_type": "group",
        "group_id": 123,
        "user_id": 456,
        "sender": {"nickname": "SensitiveNick"},
        "message": [
            {"type": "reply", "data": {"text": "quoted secret"}},
            {"type": "at", "data": {"qq": "3975680980"}},
            {"type": "text", "data": {"text": "super secret body"}},
            {"type": "image", "data": {"url": "http://secret"}},
        ],
    }

    record = runtime_stats.safe_event_record(
        event,
        message_to_text_fn=lambda message: "super secret body",
        is_allowed_group_fn=lambda event: True,
        is_at_me_fn=lambda event: True,
        is_reply_to_me_fn=lambda event: False,
        user_hash_salt="salt",
    )
    rendered = repr(record)

    assert "super secret body" not in rendered
    assert "quoted secret" not in rendered
    assert "SensitiveNick" not in rendered
    assert record["text_len"] == len("super secret body")
    assert record["text_len_bucket"] == "1-20"
    assert record["segment_types"] == {"reply": 1, "at": 1, "text": 1, "image": 1}
    assert record["has_non_text"] is True
    assert record["user_hash"] == runtime_stats.safe_user_hash(456, salt="salt")
    assert "group_id" not in record


def test_safe_user_hash_is_stable_and_salted():
    assert runtime_stats.safe_user_hash(123, salt="a") == runtime_stats.safe_user_hash(123, salt="a")
    assert runtime_stats.safe_user_hash(123, salt="a") != runtime_stats.safe_user_hash(123, salt="b")


def test_text_len_bucket_ranges():
    assert runtime_stats.text_len_bucket(0) == "0"
    assert runtime_stats.text_len_bucket(20) == "1-20"
    assert runtime_stats.text_len_bucket(80) == "21-80"
    assert runtime_stats.text_len_bucket(200) == "81-200"
    assert runtime_stats.text_len_bucket(500) == "201-500"
    assert runtime_stats.text_len_bucket(501) == "501-1200"
    assert runtime_stats.text_len_bucket(1201) == "1200+"


def test_duration_bucket_ranges():
    assert runtime_stats.duration_bucket(0) == "0ms"
    assert runtime_stats.duration_bucket(100) == "1-100ms"
    assert runtime_stats.duration_bucket(500) == "101-500ms"
    assert runtime_stats.duration_bucket(1000) == "501-1000ms"
    assert runtime_stats.duration_bucket(3000) == "1-3s"
    assert runtime_stats.duration_bucket(10000) == "3-10s"
    assert runtime_stats.duration_bucket(30000) == "10-30s"
    assert runtime_stats.duration_bucket(30001) == "30s+"


def test_dialogue_planner_shadow_stat_is_fixed_enum_only_and_content_safe():
    stat = runtime_stats.sanitize_stat_fields(
        "dialogue_planner_shadow",
        {
            "status": "observed",
            "route": "direct",
            "eligible": True,
            "thread_match": False,
            "reference_match": False,
            "addressee_match": True,
            "intent_match": False,
            "projected_fallback": True,
            "confidence": "low",
            "thread_relation": "callback",
            "reference_kind": "ambiguous",
            "speech_act": "rhetorical",
            "intent": "comfort",
            "duration_ms": 1.25,
            "current_text": "PRIVATE MESSAGE",
            "speaker_name": "PRIVATE NAME",
            "turn_offset": 3,
            "group_id": 123,
        },
    )

    assert stat == {
        "type": "runtime_stat",
        "stat": "dialogue_planner_shadow",
        "status": "observed",
        "route": "direct",
        "eligible": True,
        "thread_match": False,
        "reference_match": False,
        "addressee_match": True,
        "intent_match": False,
        "projected_fallback": True,
        "confidence": "low",
        "thread_relation": "callback",
        "reference_kind": "ambiguous",
        "speech_act": "rhetorical",
        "intent": "comfort",
        "duration_ms": 1.25,
    }
    assert "PRIVATE" not in repr(stat)


def test_dialogue_planner_shadow_latency_preserves_gate_boundary_precision():
    for raw, expected in (
        (5.999, 5.999),
        (60_001, 60_000.0),
        (-1, 0.0),
        (float("nan"), 0.0),
        (True, 0.0),
        ("5.999", 0.0),
    ):
        stat = runtime_stats.sanitize_stat_fields(
            "dialogue_planner_shadow",
            {"duration_ms": raw},
        )
        assert stat["duration_ms"] == expected


def test_dialogue_planner_shadow_runtime_enum_allowlists_match_typed_owner():
    expected = {
        "route": {item.value for item in dialogue_planner_shadow.dialogue_frame.DialogueRoute},
        "confidence": {item.value for item in dialogue_planner_shadow.PlannerConfidence},
        "thread_relation": {item.value for item in dialogue_planner_shadow.ThreadRelation},
        "reference_kind": {item.value for item in dialogue_planner_shadow.ReferenceKind},
        "speech_act": {item.value for item in dialogue_planner_shadow.SpeechAct},
        "intent": {item.value for item in dialogue_planner_shadow.DialogueIntent},
    }

    for field, values in expected.items():
        assert runtime_stats.DIALOGUE_PLANNER_SHADOW_ENUMS[field] == frozenset(
            {"unknown", *values}
        )


def test_safe_hash_and_interaction_hash_are_stable_and_salted():
    assert runtime_stats.safe_hash("abc", salt="a") == runtime_stats.safe_hash("abc", salt="a")
    assert runtime_stats.safe_hash("abc", salt="a") != runtime_stats.safe_hash("abc", salt="b")
    assert runtime_stats.safe_interaction_hash([123, "m1"], salt="a") == runtime_stats.safe_interaction_hash([123, "m1"], salt="a")
    assert runtime_stats.safe_interaction_hash([123, "m1"], salt="a") != runtime_stats.safe_interaction_hash([123, "m1"], salt="b")


def test_sanitize_stat_fields_drops_unsafe_keys_and_keeps_safe_scalars():
    stat = runtime_stats.sanitize_stat_fields(
        "route_decision",
        {
            "group_id": 123,
            "message": "secret",
            "reply_text": "secret reply",
            "prompt_len": 99,
            "query": "secret query",
            "image_url": "https://secret.example/image.png",
            "url_host": "secret.example",
            "ocr_text": "secret ocr",
            "token": "secret token",
            "nested": {"safe_count": 2, "prompt": "nested secret", "response_body": "secret response"},
            "reasons": ["message", "topic:精神状态"],
            "segment_types": {"text": 1, "image": 2},
        },
    )

    rendered = repr(stat)
    assert stat["type"] == "runtime_stat"
    assert stat["stat"] == "route_decision"
    assert "group_id" not in stat
    assert "secret" not in rendered
    assert "message" not in stat
    assert "reply_text" not in stat
    assert "prompt_len" not in stat
    assert "query" not in stat
    assert "image_url" not in stat
    assert "url_host" not in stat
    assert "ocr_text" not in stat
    assert "token" not in stat
    assert stat["nested"] == {"safe_count": 2}
    assert stat["reasons"] == ["message", "topic:精神状态"]
    assert stat["segment_types"] == {"text": 1, "image": 2}


def test_background_fact_stats_are_strict_content_safe_allowlists():
    candidate = runtime_stats.sanitize_stat_fields(
        "background_fact_candidate",
        {"status": "queued", "group_id": 101, "message": "PRIVATE", "path": "/private"},
    )
    learning = runtime_stats.sanitize_stat_fields(
        "background_fact_learning",
        {
            "status": "stored", "batch_size": 3, "proposal_count": 2,
            "stored_count": 1, "rejected_count": 1, "eligible_count": 1,
            "duration_ms": 12.5, "model_output": "PRIVATE", "exception": "PRIVATE",
        },
    )
    retrieval = runtime_stats.sanitize_stat_fields(
        "background_fact_retrieval",
        {
            "route": "direct", "status": "selected", "candidate_count": 4,
            "selected_count": 2, "rendered_chars": 88, "consumed": True,
            "duration_ms": 1.25, "query": "PRIVATE", "fact_text": "PRIVATE",
        },
    )

    assert candidate == {"type": "runtime_stat", "stat": "background_fact_candidate", "status": "queued"}
    assert learning == {
        "type": "runtime_stat", "stat": "background_fact_learning", "status": "stored",
        "batch_size": 3, "proposal_count": 2, "stored_count": 1,
        "rejected_count": 1, "eligible_count": 1, "duration_ms": 12.5,
    }
    assert retrieval == {
        "type": "runtime_stat", "stat": "background_fact_retrieval",
        "route": "direct", "status": "selected", "candidate_count": 4,
        "selected_count": 2, "rendered_chars": 88, "consumed": True,
        "duration_ms": 1.25,
    }
    assert "PRIVATE" not in repr((candidate, learning, retrieval))


def test_sanitize_stat_fields_drops_identifier_aliases_at_every_nested_level():
    stat = runtime_stats.sanitize_stat_fields(
        "hostile_identifiers",
        {
            "GROUP_ID": 101,
            "targetGroupId": 102,
            "selected-group-identifier": 103,
            "gid": 104,
            "group": 105,
            "PID": 201,
            "processId": 202,
            "thread_ident": 203,
            "osPid": 204,
            "allowed_ids": 205,
            "selected.ids": 206,
            "targetIds": 207,
            "thread-no": 208,
            "threadNumber": 209,
            "tid": 210,
            "process_handle": 211,
            "workerId": 212,
            "group_uuid": 213,
            "group_214_count": 214,
            "nested": {
                "AllowedGroupIDs": [301, 302],
                "allowed_groups": [304, 305],
                "deeper": {"nativeThreadId": 303, "safe_count": 2},
            },
            "group_count": 4,
            "target_group_configured": True,
            "interaction_id": "0123456789abcdef0123",
            "user_hash": "0123456789abcdef",
        },
    )

    assert stat == {
        "type": "runtime_stat",
        "stat": "hostile_identifiers",
        "nested": {"deeper": {"safe_count": 2}},
        "group_count": 4,
        "target_group_configured": True,
        "interaction_id": "0123456789abcdef0123",
        "user_hash": "0123456789abcdef",
    }
    rendered = repr(stat)
    for raw_identifier in (
        "101", "102", "103", "104", "105", "201", "202", "203", "204",
        "205", "206", "207", "208", "209", "210", "211", "212", "213",
        "214", "301", "302", "303", "304", "305",
    ):
        assert raw_identifier not in rendered


def test_sanitize_stat_fields_fails_closed_for_hostile_mapping_subclasses():
    class HostileDict(dict):
        def items(self):
            raise AssertionError("must not inspect hostile mapping")

    assert runtime_stats.sanitize_stat_fields("hostile", HostileDict(group_id=123)) == {
        "type": "runtime_stat",
        "stat": "hostile",
    }


def test_sanitize_stat_fields_rejects_hostile_and_numeric_mapping_keys():
    class HostileKey(str):
        def __str__(self):
            return "apparently_safe"

    stat = runtime_stats.sanitize_stat_fields(
        "hostile_keys",
        {
            HostileKey("group_id"): 701,
            "nested": {HostileKey("pid"): 702, 703: 704, "safe_count": 2},
            "worker_count": 3,
        },
    )

    assert stat == {
        "type": "runtime_stat",
        "stat": "hostile_keys",
        "nested": {"safe_count": 2},
        "worker_count": 3,
    }
    assert not any(raw in repr(stat) for raw in ("701", "702", "703", "704"))


def test_sanitize_stat_fields_accepts_only_minted_hash_shapes():
    stat = runtime_stats.sanitize_stat_fields(
        "hashes",
        {
            "interaction_id": 887766551,
            "user_hash": "raw-user-887766552",
            "nested": {
                "interaction_id": "not-a-runtime-hash",
                "user_hash": 887766553,
            },
        },
    )

    assert stat == {"type": "runtime_stat", "stat": "hashes", "nested": {}}
    assert "88776655" not in repr(stat)


def test_passive_log_sanitizer_removes_identifiers_without_stripping_content_fields():
    record = runtime_stats.sanitize_passive_identifiers(
        {
            "type": "event",
            "group_id": 801,
            "message": "ordinary-log-content-contract",
            "nested": {
                "threadHandle": 802,
                "selected.ids": [803, 804],
                "safe_count": 2,
            },
            "items": [{"process_no": 805, "status": "ok"}],
            "interaction_id": 806,
        }
    )

    assert record == {
        "type": "event",
        "message": "ordinary-log-content-contract",
        "nested": {"safe_count": 2},
        "items": [{"status": "ok"}],
    }
    assert not any(raw in repr(record) for raw in ("801", "802", "803", "804", "805", "806"))


def test_runtime_perf_fields_survive_without_content():
    stat = runtime_stats.sanitize_stat_fields(
        "interaction_finished",
        {
            "interaction_id": "abcdef0123456789abcd",
            "route": "direct",
            "kind": "direct",
            "phase": "send",
            "purpose": "direct_reply",
            "provider": "legacy_cli",
            "backend": "curl",
            "duration_ms": 1234,
            "duration_bucket": runtime_stats.duration_bucket(1234),
            "queue_wait_ms": 50,
            "e2e_ms": 2222,
            "prompt_build_ms": 12,
            "prompt_profile": "fast",
            "prompt_section_count": 10,
            "prompt_truncated_count": 1,
            "total_budget_chars": 6500,
            "total_truncated": True,
            "profile": "raw profile text should be unsafe by default",
            "input_chars": 100,
            "output_len": 20,
            "result_len": 30,
            "media_count": 1,
            "cache_hit": True,
            "inflight_joined": False,
            "duplicate_suppressed": False,
            "query_len": 12,
            "query_len_bucket": runtime_stats.length_bucket(12),
        },
    )

    assert stat["interaction_id"] == "abcdef0123456789abcd"
    assert stat["route"] == "direct"
    assert stat["duration_ms"] == 1234
    assert stat["duration_bucket"] == "1-3s"
    assert stat["queue_wait_ms"] == 50
    assert stat["e2e_ms"] == 2222
    assert stat["prompt_build_ms"] == 12
    assert stat["prompt_profile"] == "fast"
    assert stat["prompt_section_count"] == 10
    assert stat["prompt_truncated_count"] == 1
    assert stat["total_budget_chars"] == 6500
    assert stat["total_truncated"] is True
    assert "profile" not in stat


def test_search_reply_quality_stat_keeps_only_safe_low_cardinality_fields():
    stat = runtime_stats.sanitize_stat_fields(
        "web_search_reply_quality",
        {
            "assessment_status": "sufficient",
            "followup_attempted": True,
            "page_fetched": True,
            "source_count_bucket": "3-5",
            "trace_mode": "requested",
            "trace_attached": True,
            "artifact_stripped": True,
            "false_refusal_proxy": True,
            "query": "PRIVATE QUERY",
            "url": "https://private.example/item",
            "provider_topology": "private-provider",
            "evidence_text": "PRIVATE EVIDENCE",
            "score": 0.99,
        },
    )

    assert stat["assessment_status"] == "sufficient"
    assert stat["followup_attempted"] is True
    assert stat["page_fetched"] is True
    assert stat["source_count_bucket"] == "3-5"
    assert stat["trace_mode"] == "requested"
    assert stat["trace_attached"] is True
    assert stat["artifact_stripped"] is True
    assert stat["false_refusal_proxy"] is True
    rendered = repr(stat)
    assert "PRIVATE" not in rendered
    assert "private.example" not in rendered
    assert "private-provider" not in rendered
    assert "0.99" not in rendered


def test_feedback_learning_stat_has_exact_allowlist_and_fixed_enums():
    stat = runtime_stats.sanitize_stat_fields(
        "feedback_learning",
        {
            "status": "applied",
            "mode": "apply",
            "signal": "preference_rejection",
            "preference_value": "PRIVATE VALUE",
            "card": "PRIVATE CARD",
            "database_path": "/private/path",
            "timestamp": 123456.0,
            "user_key": "a" * 32,
        },
    )
    assert stat == {
        "type": "runtime_stat",
        "stat": "feedback_learning",
        "status": "applied",
        "mode": "apply",
        "signal": "preference_rejection",
    }
    hostile = runtime_stats.sanitize_stat_fields(
        "feedback_learning",
        {"status": "PRIVATE", "mode": "PRIVATE", "signal": "PRIVATE"},
    )
    assert hostile["status"] == "unknown"
    assert hostile["mode"] == "unknown"
    assert hostile["signal"] == "unknown"


def test_search_reply_quality_stat_normalizes_enum_values_and_requires_real_booleans():
    stat = runtime_stats.sanitize_stat_fields(
        "web_search_reply_quality",
        {
            "route": "PRIVATE ROUTE",
            "assessment_status": "https://private.example/a",
            "source_count_bucket": "9999",
            "trace_mode": "provider-topology",
            "followup_attempted": "yes",
            "page_fetched": 1,
            "trace_attached": True,
            "artifact_stripped": False,
            "false_refusal_proxy": "yes",
        },
    )

    assert stat == {
        "type": "runtime_stat",
        "stat": "web_search_reply_quality",
        "route": "unknown",
        "assessment_status": "unknown",
        "source_count_bucket": "unknown",
        "trace_mode": "unknown",
        "followup_attempted": False,
        "page_fetched": False,
        "trace_attached": True,
        "artifact_stripped": False,
        "false_refusal_proxy": False,
    }


def test_runtime_summary_contains_only_counters_and_uptime():
    summary = runtime_stats.runtime_summary({"events_total": 2, "send_errors": 1}, started_at=100.0, now=130.0)

    assert summary == {"uptime_s": 30, "counters": {"events_total": 2, "send_errors": 1}}


def test_search_stage_and_orchestration_stats_use_explicit_safe_allowlists():
    stage = runtime_stats.sanitize_stat_fields(
        "web_search_stage",
        {
            "stage": "primary",
            "outcome": "ok",
            "attempt_count": 4,
            "attempt_count_bucket": "3-4",
            "provider": "PRIVATE_PROVIDER",
            "query": "PRIVATE QUERY",
            "url": "https://private.example/item",
            "body": "PRIVATE BODY",
        },
    )
    orchestration = runtime_stats.sanitize_stat_fields(
        "web_search_orchestration",
        {
            "orchestrator_mode": "v2",
            "orchestrator_status": "selected_v2",
            "stop_reason": "sufficient",
            "basic_credit_equivalent_attempts": 4,
            "basic_credit_equivalent_bucket": "3-4",
            "api_key_env": "PRIVATE_ENV",
            "evidence": ["PRIVATE EVIDENCE"],
        },
    )

    assert stage == {
        "type": "runtime_stat", "stat": "web_search_stage", "stage": "primary",
        "outcome": "ok", "attempt_count": 4, "attempt_count_bucket": "3-4",
    }
    assert orchestration == {
        "type": "runtime_stat", "stat": "web_search_orchestration",
            "orchestrator_mode": "v2", "orchestrator_status": "selected_v2",
        "stop_reason": "sufficient", "basic_credit_equivalent_attempts": 4,
        "basic_credit_equivalent_bucket": "3-4",
    }
    assert "PRIVATE" not in repr((stage, orchestration))


def test_search_attempt_bucket_is_bounded():
    assert [runtime_stats.search_attempt_bucket(value) for value in (0, 1, 2, 3, 8, 16, 999)] == [
        "0", "1", "2", "3-4", "5-8", "9-16", "17+",
    ]


def test_search_stage_numeric_samples_are_bounded_before_jsonl_output():
    stage = runtime_stats.sanitize_stat_fields(
        "web_search_stage",
        {"stage": "primary", "outcome": "ok", "attempt_count": 10**9},
    )
    orchestration = runtime_stats.sanitize_stat_fields(
        "web_search_orchestration",
        {"basic_credit_equivalent_attempts": -5},
    )

    assert stage["attempt_count"] == 64
    assert orchestration["basic_credit_equivalent_attempts"] == 0


def test_search_result_jsonl_drops_group_identifiers_but_keeps_quality_fields():
    stat = runtime_stats.sanitize_stat_fields(
        "web_search_result",
        {
            "group_id": 987654321,
            "selectedGroupId": 876543210,
            "route": "direct",
            "operation": "read_url",
            "status": "ok",
            "result_count": 3,
            "assessment_status": "sufficient",
            "duration_ms": 120,
        },
    )

    assert stat == {
        "type": "runtime_stat",
        "stat": "web_search_result",
        "route": "direct",
        "operation": "read_url",
        "status": "ok",
        "result_count": 3,
        "assessment_status": "sufficient",
        "duration_ms": 120,
    }


def test_search_operation_does_not_accept_free_text():
    stat = runtime_stats.sanitize_stat_fields("web_search_result", {"operation": "PRIVATE QUERY"})
    assert stat["operation"] == "unknown"
    assert "PRIVATE QUERY" not in repr(stat)


def test_naturalness_guard_stats_keep_only_fixed_content_safe_fields():
    stat = runtime_stats.sanitize_stat_fields(
        "naturalness_guard",
        {
            "reason": "report_framing",
            "action": "retry",
            "stage": "first",
            "acceptable": False,
            "safe_to_finalize": True,
            "repair_rate_bucket": "low",
            "prompt": "PRIVATE PROMPT",
            "reply": "PRIVATE REPLY",
            "error": "PRIVATE ERROR",
        },
    )
    assert stat == {
        "type": "runtime_stat",
        "stat": "naturalness_guard",
        "reason": "report_framing",
        "action": "retry",
        "stage": "first",
        "acceptable": False,
        "safe_to_finalize": True,
        "repair_rate_bucket": "low",
    }
    assert "PRIVATE" not in repr(stat)

    hostile = runtime_stats.sanitize_stat_fields(
        "naturalness_guard",
        {"reason": "PRIVATE OUTPUT", "action": "https://private.test", "stage": object()},
    )
    assert hostile["reason"] == "unknown"
    assert hostile["action"] == "unknown"
    assert hostile["stage"] == "unknown"


def test_ocr_scheduler_stats_use_fixed_allowlists_enums_and_bounded_numbers():
    wait = runtime_stats.sanitize_stat_fields(
        "ocr_scheduler_wait",
        {
            "stage": "provider",
            "route": "direct",
            "status": "admitted",
            "queue_wait_ms": 10**12,
            "url": "https://private.example/image",
            "provider": "PRIVATE_PROVIDER",
            "ocr_text": "PRIVATE OCR",
        },
    )
    task = runtime_stats.sanitize_stat_fields(
        "ocr_scheduler_task",
        {
            "route": "background",
            "status": "queue_full",
            "pending_count": 10**9,
            "pending_limit": -5,
            "group_id": 975688631,
        },
    )
    hostile = runtime_stats.sanitize_stat_fields(
        "ocr_scheduler_context_update",
        {"stage": "private", "route": "private", "status": "private", "result_age_ms": float("inf")},
    )

    assert wait == {
        "type": "runtime_stat",
        "stat": "ocr_scheduler_wait",
        "stage": "provider",
        "route": "direct",
        "status": "admitted",
        "queue_wait_ms": 3_600_000,
    }
    assert task == {
        "type": "runtime_stat",
        "stat": "ocr_scheduler_task",
        "route": "background",
        "status": "queue_full",
        "pending_count": 10_000,
        "pending_limit": 0,
    }
    assert hostile == {
        "type": "runtime_stat",
        "stat": "ocr_scheduler_context_update",
        "stage": "unknown",
        "route": "unknown",
        "status": "unknown",
        "result_age_ms": 0,
    }
    assert "PRIVATE" not in repr((wait, task, hostile))
    assert "975688631" not in repr((wait, task, hostile))


def test_local_ocr_stats_are_fixed_bounded_and_content_free():
    local = runtime_stats.sanitize_stat_fields(
        "ocr_local_result",
        {
            "route": "direct",
            "status": "ok",
            "error_type": "none",
            "duration_ms": 10**12,
            "line_count_bucket": "5-16",
            "result_len_bucket": "121-400",
            "confidence_bucket": "high",
            "prewarmed": True,
            "ocr_text": "PRIVATE OCR",
            "image_hash": "PRIVATE_HASH",
            "endpoint": "https://private.example",
            "group_id": 975688631,
        },
    )
    direct = runtime_stats.sanitize_stat_fields(
        "ocr_local_direct_result",
        {
            "status": "included",
            "inclusion_source": "local",
            "local_limit": 10**9,
            "result_count": -1,
            "semantic_continuation": True,
            "semantic_overlapped": True,
            "message_id": "PRIVATE_MESSAGE",
        },
    )
    continuation = runtime_stats.sanitize_stat_fields(
        "ocr_semantic_continuation",
        {
            "status": "completed",
            "pending_count": 10**9,
            "pending_limit": -1,
            "result_count": 3,
            "ok_count": 2,
            "duration_ms": float("inf"),
            "result_age_ms": 10**12,
            "updated": True,
            "provider": "PRIVATE_PROVIDER",
            "result_text": "PRIVATE RESULT",
        },
    )

    assert local == {
        "type": "runtime_stat",
        "stat": "ocr_local_result",
        "route": "direct",
        "status": "ok",
        "error_type": "none",
        "duration_ms": 3_600_000,
        "line_count_bucket": "5-16",
        "result_len_bucket": "121-400",
        "confidence_bucket": "high",
        "prewarmed": True,
    }
    assert direct == {
        "type": "runtime_stat",
        "stat": "ocr_local_direct_result",
        "status": "included",
        "inclusion_source": "local",
        "local_limit": 10_000,
        "result_count": 0,
        "semantic_continuation": True,
        "semantic_overlapped": True,
    }
    assert continuation == {
        "type": "runtime_stat",
        "stat": "ocr_semantic_continuation",
        "status": "completed",
        "pending_count": 10_000,
        "pending_limit": 0,
        "result_count": 3,
        "ok_count": 2,
        "duration_ms": 0,
        "result_age_ms": 3_600_000,
        "updated": True,
    }
    rendered = repr((local, direct, continuation))
    assert "PRIVATE" not in rendered
    assert "975688631" not in rendered
    assert "private.example" not in rendered


def test_local_empty_stage_shadow_stat_is_fixed_and_content_free():
    value = runtime_stats.sanitize_stat_fields(
        "ocr_local_empty_stage_shadow",
        {
            "route": "background",
            "stage": "below_confidence",
            "diagnostic_available": True,
            "production_result_unchanged": True,
            "ocr_text": "PRIVATE OCR",
            "coordinates": "PRIVATE COORDINATES",
            "confidence_value": 0.49,
            "group_id": 975688631,
        },
    )
    hostile = runtime_stats.sanitize_stat_fields(
        "ocr_local_empty_stage_shadow",
        {
            "route": "PRIVATE",
            "stage": "PRIVATE",
            "diagnostic_available": "yes",
            "production_result_unchanged": "yes",
        },
    )

    assert value == {
        "type": "runtime_stat",
        "stat": "ocr_local_empty_stage_shadow",
        "route": "background",
        "stage": "below_confidence",
        "diagnostic_available": True,
        "production_result_unchanged": True,
    }
    assert hostile == {
        "type": "runtime_stat",
        "stat": "ocr_local_empty_stage_shadow",
        "route": "unknown",
        "stage": "unknown",
        "diagnostic_available": False,
        "production_result_unchanged": False,
    }
    assert "PRIVATE" not in repr((value, hostile))
    assert "975688631" not in repr((value, hostile))


def test_direct_local_inclusion_shadow_stats_are_fixed_bounded_and_content_free():
    value = runtime_stats.sanitize_stat_fields(
        "ocr_direct_local_inclusion_shadow",
        {
            "stage": "late_completion",
            "status": "completed",
            "inclusion_source": "semantic_cache",
            "control_captured": False,
            "projected_captured": True,
            "duration_ms": 10**12,
            "additional_wait_ms": 10**12,
            "error_stage": "unknown",
            "ocr_text": "PRIVATE OCR",
            "media_context": "PRIVATE CONTEXT",
            "image_url": "https://private.example",
            "group_id": 975688631,
            "message_id": "PRIVATE_MESSAGE",
        },
    )
    hostile = runtime_stats.sanitize_stat_fields(
        "ocr_direct_local_inclusion_shadow",
        {
            "stage": "private-stage",
            "status": "private-status",
            "inclusion_source": "private-source",
            "control_captured": "yes",
            "projected_captured": "yes",
            "duration_ms": float("inf"),
            "additional_wait_ms": float("nan"),
            "error_stage": "private-owner",
        },
    )

    assert value == {
        "type": "runtime_stat",
        "stat": "ocr_direct_local_inclusion_shadow",
        "stage": "late_completion",
        "status": "completed",
        "inclusion_source": "semantic_cache",
        "control_captured": False,
        "projected_captured": True,
        "duration_ms": 3_600_000,
        "additional_wait_ms": 3_600_000,
        "error_stage": "unknown",
    }
    assert hostile == {
        "type": "runtime_stat",
        "stat": "ocr_direct_local_inclusion_shadow",
        "stage": "unknown",
        "status": "unknown",
        "inclusion_source": "unknown",
        "control_captured": False,
        "projected_captured": False,
        "duration_ms": 0,
        "additional_wait_ms": 0,
        "error_stage": "unknown",
    }
    rendered = repr((value, hostile))
    assert "PRIVATE" not in rendered
    assert "975688631" not in rendered
    assert "private.example" not in rendered


def test_local_ocr_stats_normalize_unapproved_enums_and_booleans():
    local = runtime_stats.sanitize_stat_fields(
        "ocr_local_result",
        {
            "route": "private-route",
            "status": "private-status",
            "error_type": "private-error",
            "line_count_bucket": "private-lines",
            "result_len_bucket": "private-length",
            "confidence_bucket": "private-confidence",
            "prewarmed": "yes",
        },
    )
    direct = runtime_stats.sanitize_stat_fields(
        "ocr_local_direct_result",
        {
            "status": "private-status",
            "inclusion_source": "private-source",
            "semantic_continuation": "yes",
            "semantic_overlapped": "yes",
        },
    )

    assert local["route"] == "unknown"
    assert local["status"] == "unknown"
    assert local["error_type"] == "unknown"
    assert local["line_count_bucket"] == "unknown"
    assert local["result_len_bucket"] == "unknown"
    assert local["confidence_bucket"] == "unknown"
    assert local["prewarmed"] is False
    assert direct["status"] == "unknown"
    assert direct["inclusion_source"] == "unknown"
    assert direct["semantic_continuation"] is False
    assert direct["semantic_overlapped"] is False


def test_semantic_skip_shadow_stats_are_fixed_bounded_and_content_free():
    candidate = runtime_stats.sanitize_stat_fields(
        "ocr_semantic_skip_shadow",
        {
            "status": "candidate",
            "decision": "eligible",
            "reason": "eligible",
            "request_class": "text_only",
            "local_char_bucket": "12-40",
            "local_line_bucket": "2-4",
            "local_confidence_bucket": "high",
            "semantic_status": "pending",
            "comparison": "pending",
            "description_present": False,
            "duration_ms": 10**12,
            "request_text": "PRIVATE REQUEST",
            "local_text": "PRIVATE LOCAL",
            "semantic_text": "PRIVATE SEMANTIC",
            "image_hash": "PRIVATE_HASH",
            "endpoint": "https://private.example",
            "group_id": 975688631,
        },
    )
    hostile = runtime_stats.sanitize_stat_fields(
        "ocr_semantic_skip_shadow",
        {
            "status": "private-status",
            "decision": "private-decision",
            "reason": "private-reason",
            "request_class": "private-class",
            "local_char_bucket": "private-chars",
            "local_line_bucket": "private-lines",
            "local_confidence_bucket": "private-confidence",
            "semantic_status": "private-semantic",
            "comparison": "private-comparison",
            "description_present": "yes",
            "duration_ms": float("inf"),
        },
    )

    assert candidate == {
        "type": "runtime_stat",
        "stat": "ocr_semantic_skip_shadow",
        "status": "candidate",
        "decision": "eligible",
        "reason": "eligible",
        "request_class": "text_only",
        "local_char_bucket": "12-40",
        "local_line_bucket": "2-4",
        "local_confidence_bucket": "high",
        "semantic_status": "pending",
        "comparison": "pending",
        "description_present": False,
        "duration_ms": 3_600_000,
    }
    assert hostile == {
        "type": "runtime_stat",
        "stat": "ocr_semantic_skip_shadow",
        "status": "unknown",
        "decision": "unknown",
        "reason": "unknown",
        "request_class": "unknown",
        "local_char_bucket": "unknown",
        "local_line_bucket": "unknown",
        "local_confidence_bucket": "unknown",
        "semantic_status": "unknown",
        "comparison": "unknown",
        "description_present": False,
        "duration_ms": 0,
    }
    rendered = repr((candidate, hostile))
    assert "PRIVATE" not in rendered
    assert "975688631" not in rendered
    assert "private.example" not in rendered


def test_background_semantic_skip_shadow_stats_are_separate_and_content_free():
    value = runtime_stats.sanitize_stat_fields(
        "ocr_background_semantic_skip_shadow",
        {
            "status": "completed",
            "decision": "eligible",
            "reason": "eligible",
            "request_class": "background",
            "local_char_bucket": "41-120",
            "local_line_bucket": "2-4",
            "local_confidence_bucket": "high",
            "semantic_status": "ok",
            "comparison": "high",
            "description_present": False,
            "duration_ms": 4200,
            "local_text": "PRIVATE LOCAL",
            "semantic_text": "PRIVATE SEMANTIC",
            "image_url": "https://private.example",
            "group_id": 975688631,
        },
    )

    assert value == {
        "type": "runtime_stat",
        "stat": "ocr_background_semantic_skip_shadow",
        "status": "completed",
        "decision": "eligible",
        "reason": "eligible",
        "request_class": "background",
        "local_char_bucket": "41-120",
        "local_line_bucket": "2-4",
        "local_confidence_bucket": "high",
        "semantic_status": "ok",
        "comparison": "high",
        "description_present": False,
        "duration_ms": 4200,
    }
    rendered = repr(value)
    assert "PRIVATE" not in rendered
    assert "975688631" not in rendered
    assert "private.example" not in rendered


def test_background_confidence_shadow_stats_are_paired_bounded_and_content_free():
    value = runtime_stats.sanitize_stat_fields(
        "ocr_background_confidence_shadow",
        {
            "status": "completed",
            "eligibility_pair": "treatment_only",
            "control_reason": "local_low_confidence",
            "treatment_reason": "eligible",
            "local_char_bucket": "41-120",
            "local_line_bucket": "5-16",
            "local_confidence_bucket": "medium",
            "semantic_status": "ok",
            "comparison": "high",
            "description_present": True,
            "duration_ms": 10**12,
            "local_text": "PRIVATE LOCAL",
            "semantic_text": "PRIVATE SEMANTIC",
            "provider": "PRIVATE PROVIDER",
            "group_id": 975688631,
        },
    )
    hostile = runtime_stats.sanitize_stat_fields(
        "ocr_background_confidence_shadow",
        {
            "status": "PRIVATE",
            "eligibility_pair": "PRIVATE",
            "control_reason": "PRIVATE",
            "treatment_reason": "PRIVATE",
            "local_char_bucket": "PRIVATE",
            "local_line_bucket": "PRIVATE",
            "local_confidence_bucket": "PRIVATE",
            "semantic_status": "PRIVATE",
            "comparison": "PRIVATE",
            "description_present": "yes",
            "duration_ms": float("inf"),
        },
    )

    assert value == {
        "type": "runtime_stat",
        "stat": "ocr_background_confidence_shadow",
        "status": "completed",
        "eligibility_pair": "treatment_only",
        "control_reason": "local_low_confidence",
        "treatment_reason": "eligible",
        "local_char_bucket": "41-120",
        "local_line_bucket": "5-16",
        "local_confidence_bucket": "medium",
        "semantic_status": "ok",
        "comparison": "high",
        "description_present": True,
        "duration_ms": 3_600_000,
    }
    assert hostile == {
        "type": "runtime_stat",
        "stat": "ocr_background_confidence_shadow",
        "status": "unknown",
        "eligibility_pair": "unknown",
        "control_reason": "unknown",
        "treatment_reason": "unknown",
        "local_char_bucket": "unknown",
        "local_line_bucket": "unknown",
        "local_confidence_bucket": "unknown",
        "semantic_status": "unknown",
        "comparison": "unknown",
        "description_present": False,
        "duration_ms": 0,
    }
    rendered = repr((value, hostile))
    assert "PRIVATE" not in rendered
    assert "975688631" not in rendered


def test_background_confidence_shadow_error_stage_is_fixed_and_content_free():
    value = runtime_stats.sanitize_stat_fields(
        "ocr_background_confidence_shadow",
        {
            "status": "error",
            "eligibility_pair": "unknown",
            "control_reason": "unknown",
            "treatment_reason": "unknown",
            "local_char_bucket": "unknown",
            "local_line_bucket": "unknown",
            "local_confidence_bucket": "unknown",
            "semantic_status": "error",
            "comparison": "semantic_error",
            "description_present": False,
            "duration_ms": 0,
            "error_stage": "candidate_owner",
            "exception": "PRIVATE OWNER ERROR",
            "input_path": "/private/runtime_stats.jsonl",
        },
    )
    hostile = runtime_stats.sanitize_stat_fields(
        "ocr_background_confidence_shadow",
        {"status": "error", "error_stage": "PRIVATE STAGE"},
    )

    assert value == {
        "type": "runtime_stat",
        "stat": "ocr_background_confidence_shadow",
        "status": "error",
        "eligibility_pair": "unknown",
        "control_reason": "unknown",
        "treatment_reason": "unknown",
        "local_char_bucket": "unknown",
        "local_line_bucket": "unknown",
        "local_confidence_bucket": "unknown",
        "semantic_status": "error",
        "comparison": "semantic_error",
        "description_present": False,
        "duration_ms": 0,
        "error_stage": "candidate_owner",
    }
    assert hostile == {
        "type": "runtime_stat",
        "stat": "ocr_background_confidence_shadow",
        "status": "error",
        "error_stage": "unknown",
    }
    assert "PRIVATE" not in repr((value, hostile))
    assert "runtime_stats.jsonl" not in repr((value, hostile))


def test_semantic_skip_shadow_request_classes_cannot_cross_stat_surfaces():
    direct = runtime_stats.sanitize_stat_fields(
        "ocr_semantic_skip_shadow",
        {"request_class": "background"},
    )
    background = runtime_stats.sanitize_stat_fields(
        "ocr_background_semantic_skip_shadow",
        {"request_class": "text_only"},
    )

    assert direct["request_class"] == "unknown"
    assert background["request_class"] == "unknown"


def test_ocr_preprocess_and_content_cache_stats_are_fixed_bounded_and_hash_free():
    preprocess = runtime_stats.sanitize_stat_fields(
        "ocr_preprocess_result",
        {
            "route": "direct",
            "status": "ok",
            "error_type": "none",
            "duration_ms": 10**12,
            "source_bytes_bucket": "8-16m",
            "output_bytes_bucket": "256k-1m",
            "source_pixels_bucket": "8-24mp",
            "output_pixels_bucket": "4-8mp",
            "dimension_bucket": "4-8k",
            "frame_count_bucket": "2-4",
            "media_kind": "png",
            "animated": True,
            "resized": True,
            "reencoded": True,
            "content_sha256": "PRIVATE_HASH",
            "width": 1234,
            "url": "https://private.example/image",
        },
    )
    cache = runtime_stats.sanitize_stat_fields(
        "ocr_cache_event",
        {
            "cache_level": "normalized_content",
            "route": "background",
            "status": "hit",
            "cache_size": 10**9,
            "duration_ms": float("inf"),
            "hash": "PRIVATE_HASH",
            "file_id": "PRIVATE_FILE",
        },
    )
    hostile = runtime_stats.sanitize_stat_fields(
        "ocr_preprocess_result",
        {
            "route": "private",
            "status": "private",
            "error_type": "private",
            "source_bytes_bucket": "private",
            "animated": "yes",
        },
    )

    assert preprocess == {
        "type": "runtime_stat",
        "stat": "ocr_preprocess_result",
        "route": "direct",
        "status": "ok",
        "error_type": "none",
        "duration_ms": 3_600_000,
        "source_bytes_bucket": "8-16m",
        "output_bytes_bucket": "256k-1m",
        "source_pixels_bucket": "8-24mp",
        "output_pixels_bucket": "4-8mp",
        "dimension_bucket": "4-8k",
        "frame_count_bucket": "2-4",
        "media_kind": "png",
        "animated": True,
        "resized": True,
        "reencoded": True,
    }
    assert cache == {
        "type": "runtime_stat",
        "stat": "ocr_cache_event",
        "cache_level": "normalized_content",
        "route": "background",
        "status": "hit",
        "cache_size": 10_000,
        "duration_ms": 0,
    }
    assert hostile == {
        "type": "runtime_stat",
        "stat": "ocr_preprocess_result",
        "route": "unknown",
        "status": "unknown",
        "error_type": "unknown",
        "source_bytes_bucket": "unknown",
        "animated": False,
    }
    assert "PRIVATE" not in repr((preprocess, cache, hostile))
    assert "private.example" not in repr((preprocess, cache, hostile))


def test_ocr_scheduler_stats_accept_preprocess_and_local_stages_as_fixed_enums():
    safe = runtime_stats.sanitize_stat_fields(
        "ocr_scheduler_wait",
        {
            "stage": "preprocess",
            "route": "direct",
            "status": "admitted",
            "queue_wait_ms": 5,
        },
    )

    local = runtime_stats.sanitize_stat_fields(
        "ocr_scheduler_wait",
        {
            "stage": "local",
            "route": "direct",
            "status": "admitted",
            "queue_wait_ms": 2,
        },
    )

    assert safe["stage"] == "preprocess"
    assert local["stage"] == "local"


def test_phase9_local_context_update_stats_are_bounded_and_content_free():
    safe = runtime_stats.sanitize_stat_fields(
        "ocr_local_context_update",
        {
            "status": "updated",
            "semantic_scheduled": True,
            "result_len_bucket": "41-120",
            "result_age_ms": 10**12,
            "duration_ms": float("inf"),
            "ocr_text": "PRIVATE LOCAL",
            "semantic_text": "PRIVATE SEMANTIC",
            "group_id": 975688631,
            "message_id": "PRIVATE_MESSAGE",
            "endpoint": "https://private.example",
        },
    )
    hostile = runtime_stats.sanitize_stat_fields(
        "ocr_local_context_update",
        {
            "status": "private-status",
            "semantic_scheduled": "yes",
            "result_len_bucket": "private-bucket",
        },
    )

    assert safe == {
        "type": "runtime_stat",
        "stat": "ocr_local_context_update",
        "status": "updated",
        "semantic_scheduled": True,
        "result_len_bucket": "41-120",
        "result_age_ms": 3_600_000,
        "duration_ms": 0,
    }
    assert hostile["status"] == "unknown"
    assert hostile["semantic_scheduled"] is False
    assert hostile["result_len_bucket"] == "unknown"
    rendered = repr((safe, hostile))
    assert "PRIVATE" not in rendered
    assert "975688631" not in rendered
    assert "private.example" not in rendered


def test_episodic_memory_stats_are_strict_aggregate_allowlists():
    candidate = runtime_stats.sanitize_stat_fields(
        "episodic_memory_candidate",
        {
            "status": "queued",
            "group_id": 101,
            "message": "PRIVATE",
            "episode_key": "PRIVATE",
        },
    )
    learning = runtime_stats.sanitize_stat_fields(
        "episodic_memory_learning",
        {
            "status": "stored",
            "batch_size": 3,
            "stored_count": 2,
            "duplicate_count": 1,
            "abstained_count": 0,
            "rejected_count": 0,
            "error_count": 0,
            "duration_ms": 4.5,
            "topic": "PRIVATE",
            "turn_key": "PRIVATE",
        },
    )

    assert candidate == {
        "type": "runtime_stat",
        "stat": "episodic_memory_candidate",
        "status": "queued",
    }
    assert learning == {
        "type": "runtime_stat",
        "stat": "episodic_memory_learning",
        "status": "stored",
        "batch_size": 3,
        "stored_count": 2,
        "duplicate_count": 1,
        "abstained_count": 0,
        "rejected_count": 0,
        "error_count": 0,
        "duration_ms": 4.5,
    }
    assert "PRIVATE" not in repr((candidate, learning))

def test_episodic_projection_stats_are_strict_aggregate_allowlists():
    candidate = runtime_stats.sanitize_stat_fields(
        "episodic_memory_projection_candidate",
        {
            "status": "queued",
            "group_id": 975688631,
            "episode_key": "PRIVATE",
            "prompt": "PRIVATE",
        },
    )
    projection = runtime_stats.sanitize_stat_fields(
        "episodic_memory_projection",
        {
            "status": "stored",
            "candidate_count": 4,
            "attempted_count": 2,
            "stored_count": 1,
            "duplicate_count": 1,
            "rejected_count": 0,
            "error_count": 0,
            "source_count": 3,
            "item_count": 2,
            "duration_ms": 12.5,
            "group_id": 975688631,
            "topic": "PRIVATE",
            "model": "PRIVATE",
            "exception": "PRIVATE",
        },
    )

    assert candidate == {
        "type": "runtime_stat",
        "stat": "episodic_memory_projection_candidate",
        "status": "queued",
    }
    assert projection == {
        "type": "runtime_stat",
        "stat": "episodic_memory_projection",
        "status": "stored",
        "candidate_count": 4,
        "attempted_count": 2,
        "stored_count": 1,
        "duplicate_count": 1,
        "rejected_count": 0,
        "error_count": 0,
        "source_count": 3,
        "item_count": 2,
        "duration_ms": 12.5,
    }
    assert "PRIVATE" not in repr((candidate, projection))
    assert "975688631" not in repr((candidate, projection))


def test_episodic_reconciliation_stats_are_strict_aggregate_allowlists():
    candidate = runtime_stats.sanitize_stat_fields(
        "episodic_memory_reconciliation_candidate",
        {
            "status": "coalesced",
            "group_id": 975688631,
            "checkpoint": "PRIVATE",
        },
    )
    reconciliation = runtime_stats.sanitize_stat_fields(
        "episodic_memory_reconciliation",
        {
            "status": "stored",
            "scanned_count": 8,
            "stored_count": 2,
            "upgraded_count": 3,
            "duplicate_count": 1,
            "filtered_count": 1,
            "abstained_count": 0,
            "rejected_count": 1,
            "error_count": 0,
            "projection_reset_count": 1,
            "more_available": True,
            "content_hidden": True,
            "identifiers_hidden": True,
            "duration_ms": 7.5,
            "group_id": 975688631,
            "checkpoint": "PRIVATE",
            "text": "PRIVATE",
            "path": "/private/path",
        },
    )

    assert candidate == {
        "type": "runtime_stat",
        "stat": "episodic_memory_reconciliation_candidate",
        "status": "coalesced",
    }
    assert reconciliation == {
        "type": "runtime_stat",
        "stat": "episodic_memory_reconciliation",
        "status": "stored",
        "scanned_count": 8,
        "stored_count": 2,
        "upgraded_count": 3,
        "duplicate_count": 1,
        "filtered_count": 1,
        "abstained_count": 0,
        "rejected_count": 1,
        "error_count": 0,
        "projection_reset_count": 1,
        "more_available": True,
        "content_hidden": True,
        "identifiers_hidden": True,
        "duration_ms": 7.5,
    }
    rendered = repr((candidate, reconciliation))
    assert "PRIVATE" not in rendered
    assert "975688631" not in rendered
    assert "/private/path" not in rendered
