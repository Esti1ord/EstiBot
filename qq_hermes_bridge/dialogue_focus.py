"""Pure, request-local current-turn projection; not a semantic thread classifier."""
from __future__ import annotations

import json
from dataclasses import dataclass, field, replace

from . import dialogue_frame


FOCUS_RULE = (
    "本次任务由当前消息决定，不由队列等待期间的新消息或旧回答决定。先回答当前实际问的那一点；"
    "追问只补新问题，纠正先核对被纠正的对象，换题不续写旧建议。引用是明确关联；同一发言人、"
    "时间相邻都只表示可能有关，不证明同一话题。旁支和后续消息只用于避免过时插话，不能替换当前问题；"
    "短句指代不明时保留不确定，不能把不同人的立场合成一个人的观点。关系标签只供理解，不在回复中展示。"
)


@dataclass(frozen=True, slots=True, repr=False)
class TurnFocus:
    sender: str = field(repr=False)
    current_text: str = field(repr=False)
    quote: str = field(repr=False)
    recent: str = field(repr=False)

    def __post_init__(self) -> None:
        for key, maximum in (("sender", 100), ("current_text", 3500), ("quote", 1000), ("recent", 1200)):
            value = getattr(self, key)
            if type(value) is not str or len(value) > maximum:
                raise ValueError("focus:invalid_field")

    def __repr__(self) -> str:
        return "TurnFocus()"


def validate(value: object) -> TurnFocus:
    if type(value) is not TurnFocus:
        raise ValueError("focus:invalid_type")
    return replace(value)


def project(frame: object, *, quoted_message_id: str = "") -> TurnFocus | None:
    """Revalidate the existing snapshot; retain uncertainty and bounded history."""
    if type(frame) is not dialogue_frame.ConversationFrame or type(quoted_message_id) is not str:
        return None
    try:
        frame = replace(frame)  # Canonical frame owner deeply validates nested values.
    except (TypeError, ValueError):
        return None
    current = frame.current
    participants: dict[str, str] = {}

    def label(speaker_id: str, name: str) -> str:
        if speaker_id and speaker_id == current.self_id:
            return "self"
        if not speaker_id:
            return "unknown"
        if speaker_id not in participants:
            participants[speaker_id] = f"p{len(participants) + 1}"
        return participants[speaker_id]

    sender = f"{label(current.user_id, current.sender_name)}（{current.sender_name[:40]}）"
    turns = frame.recent_turns
    current_indices = [i for i, turn in enumerate(turns) if current.message_id and turn.message_id == current.message_id]
    boundary = current_indices[0] if len(current_indices) == 1 else len(turns)
    quoted_indices = [i for i, turn in enumerate(turns) if quoted_message_id and turn.message_id == quoted_message_id]
    quote_index = quoted_indices[0] if len(quoted_indices) == 1 else -1
    candidates: list[tuple[int, int, str, dialogue_frame.ConversationTurn]] = []
    same_count = bot_count = ambient_count = later_count = 0
    for index in range(len(turns) - 1, -1, -1):
        turn = turns[index]
        if turn.is_pending_bot or (current.message_id and turn.message_id == current.message_id):
            continue
        if index == quote_index:
            rank, relation = 0, "explicit_quote"
        elif index > boundary:
            later_count += 1
            if later_count > 2:
                continue
            rank, relation = 4, "arrived_after_current_not_new_task"
        elif current.user_id and turn.speaker_id == current.user_id:
            same_count += 1
            if same_count > 2:
                continue
            rank, relation = 1, "same_author_not_confirmed_thread"
        elif current.self_id and turn.speaker_id == current.self_id:
            bot_count += 1
            if bot_count > 1:
                continue
            rank, relation = 2, "prior_self_reply_not_verified_fact"
        else:
            ambient_count += 1
            if ambient_count > 3:
                continue
            rank, relation = 3, "ambient_not_confirmed_thread"
        candidates.append((rank, index, relation, turn))
    selected: list[tuple[int, str]] = []
    used = 0
    for rank, index, relation, turn in sorted(candidates, key=lambda row: (row[0], -row[1])):
        row = json.dumps({
            "speaker": label(turn.speaker_id, turn.speaker_name),
            "name": turn.speaker_name[:24],
            "relation": relation,
            "text": turn.text[:120],
        }, ensure_ascii=False, separators=(",", ":"))
        if used + len(row) + 1 > 1200:
            continue
        selected.append((index, row))
        used += len(row) + 1
    return TurnFocus(
        sender=sender,
        current_text=frame.prompt_user_text[:3500],
        quote=frame.reply_context[:1000],
        recent="\n".join(row for _, row in sorted(selected)) or "（暂无可关联前文）",
    )
