"""Deterministic no-side-effect administrator preview composition."""
from __future__ import annotations

from . import conversation_state, prompt_service, session_rhythm
from .style_learning import (
    GroupStyleLearningService,
    StyleCard,
    SyntheticPreviewInput,
    SyntheticPreviewResult,
    UserStyleCard,
)


_SYNTHETIC_PERSONA = "Esti 是熟悉的群聊伙伴；诚实、自然、简短。"


def preview_style(
    group_id: int,
    preview: SyntheticPreviewInput,
    *,
    style_service: GroupStyleLearningService,
    speaker_key: str = "",
    compiler: str = "social_v2",
    reply_strategy: str | None = None,
    session_state: session_rhythm.SessionRhythmState | None = None,
    group_style_card: StyleCard | None = None,
    user_style_card: UserStyleCard | None = None,
) -> SyntheticPreviewResult:
    if type(group_id) is not int or not 0 < group_id < 10**32:
        raise ValueError("invalid group")
    if type(preview) is not SyntheticPreviewInput or type(style_service) is not GroupStyleLearningService:
        raise TypeError("invalid preview request")
    selected_compiler = compiler if compiler in {"social_v2", "envelope", "legacy"} else "social_v2"
    selected_reply_strategy = (
        reply_strategy
        if reply_strategy in {"legacy", "reply_brief"}
        else "legacy" if selected_compiler == "legacy" else "reply_brief"
    )
    fact_mode = (
        conversation_state.FactMode.SEARCHED if preview.searched
        else conversation_state.FactMode.UNCERTAIN if preview.uncertain
        else conversation_state.FactMode.LOCAL_CONTEXT
    )
    signals = conversation_state.classify_turn_signals(preview.current_text, is_sensitive=preview.sensitive)
    conversation_input = conversation_state.ConversationInput(
        route=conversation_state.ReplyRoute.PROACTIVE if preview.proactive else conversation_state.ReplyRoute.DIRECT,
        current=signals,
        fact_mode=fact_mode,
        quoted_sender_present=preview.quoted,
        quote_is_target=preview.quoted,
        reply_to_bot=preview.reply_to_bot,
        explicit_group_address=preview.explicit_group_address,
        proactive_candidate=preview.proactive,
        insertion_point=preview.insertion_point,
        active_speaker_count=2 if preview.proactive else 1,
    )
    decision = conversation_state.resolve_reply(conversation_input)
    if decision.brief is None:
        return SyntheticPreviewResult(
            reply_brief=(("decision", "silent"), ("reason", decision.silence.reason.value if decision.silence else "no_insertion_point")),
            compiler=selected_compiler,
            profile=f"{selected_compiler}_{'proactive' if preview.proactive else 'direct'}",
            silent=True,
        )
    brief = decision.brief
    state = session_state if type(session_state) is session_rhythm.SessionRhythmState else session_rhythm.SessionRhythmState()
    resolution = session_rhythm.resolve_session_style(state, brief)
    brief = resolution.brief
    legacy = selected_reply_strategy == "legacy"
    group_card = (
        group_style_card
        if type(group_style_card) is StyleCard
        else style_service.preview_style_card(group_id)
    ) if not legacy else StyleCard()
    user_card = (
        style_service.preview_user_style_card(
            group_id,
            speaker_key=speaker_key,
            current_message=preview.current_text,
            eligible=bool(speaker_key and not preview.proactive),
            persistent_card=user_style_card if type(user_style_card) is UserStyleCard else None,
        )
        if not legacy
        else UserStyleCard()
    )
    common = {
        "group_id": group_id,
        "date_context": "（合成预览不解析运行时日期）",
        "context_summaries": "（合成预览不读取历史摘要）",
        "recent_context": "（仅使用当前合成输入）",
        "persona": _SYNTHETIC_PERSONA,
        "external_search_context": (
            "状态：合成预览标记为已有搜索证据。" if preview.searched
            else "状态：合成预览标记为证据不足。" if preview.uncertain
            else "状态：合成预览无需搜索。"
        ),
        "reply_brief": brief,
        "reply_strategy": selected_reply_strategy,
        "group_style_card": group_card.text if group_card.active else "",
        "session_style_card": resolution.card.text if resolution.card.active and not legacy else "",
    }
    if preview.proactive:
        kwargs = {**common, "reasons": ["synthetic_preview"]}
        rendered = (
            prompt_service.build_rendered_proactive_social_v2(**kwargs)
            if selected_compiler == "social_v2"
            else prompt_service.build_rendered_proactive_envelope(**kwargs)
            if selected_compiler == "envelope"
            else prompt_service.build_rendered_proactive_prompt(**kwargs)
        )
    else:
        kwargs = {
            **common,
            "reply_context": "（合成引用存在）" if preview.quoted else "（无合成引用）",
            "reply_to_bot_note": "（合成连续回复）" if preview.reply_to_bot else "（非连续回复）",
            "nick": "synthetic_sender",
            "user_id": 0,
            "mentioned_labels": "（无）",
            "user_text": preview.current_text,
            "person_profile": "（合成预览不读取群友资料）",
            "mentioned_profiles": "（无）",
            "related_profiles": "（无）",
            "max_prompt_chars": 1200,
            "style_hint": (
                prompt_service.PINNED_LEGACY_STYLE_HINT
                if legacy
                else conversation_state.style_guidance_for(brief)
            ),
            "learning_context": "（合成预览不读取旧学习文本）",
            "direct_prompt_profile": "rich",
            "total_budget_chars": 6000,
            "user_style_card": user_card.text if user_card.active else "",
        }
        rendered = (
            prompt_service.build_rendered_chat_social_v2(**kwargs)
            if selected_compiler == "social_v2"
            else prompt_service.build_rendered_chat_envelope(**kwargs)
            if selected_compiler == "envelope"
            else prompt_service.build_rendered_chat_prompt(**kwargs)
        )
    profile = str(getattr(rendered, "profile", "") or f"{selected_compiler}_{'proactive' if preview.proactive else 'direct'}")[:64]
    group_features = tuple(sorted(group_card.applied_features)) if group_card.active else ()
    user_features = tuple(sorted(item for item in user_card.preferences if item[0] != "nickname")) if user_card.active else ()
    categories = tuple(sorted(
        {name for name, _ in (*group_features, *user_features)}
        | ({"session"} if resolution.card.active and not legacy else set())
    ))
    return SyntheticPreviewResult(
        reply_brief=(("mode", brief.mode.value), ("addressee", brief.addressee.value),
                     ("stance", brief.stance.value), ("detail", brief.detail.value),
                     ("social_risk", brief.social_risk.value), ("fact_mode", brief.fact_mode.value),
                     ("continuity", brief.continuity.value), ("confidence", brief.confidence.value)),
        group_style=group_features,
        user_style=user_features,
        selected_categories=categories,
        compiler=selected_compiler,
        profile=profile,
        total_truncated=bool(getattr(rendered, "total_truncated", False)),
        precedence_applied=not legacy,
    )
