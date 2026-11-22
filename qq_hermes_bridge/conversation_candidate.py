"""Explicit cumulative candidate stages under the existing single-group scope."""
from .conversation_controller import Controller
from .conversation_expression import ExpressionContextController, DirectExpressionController
from .conversation_plan_repair import RepairController

STAGES = ("participation", "context", "language", "unedited", "release", "continuity")


def parse_stage(value):
    return value if type(value) is str and value in STAGES else ""


def build(stage, targets, *, name_entry=False, **kwargs):
    stage = parse_stage(stage)
    cls = (RepairController if stage == "participation" else
           ExpressionContextController if stage == "context" else
           DirectExpressionController if stage else Controller)
    return cls(targets, final_recheck=stage == "continuity",
               plan_optional=stage == "context",
               allow_unaddressed=bool(stage and name_entry and not targets.reply_required), **kwargs)


def unedited(stage):
    return stage in ("unedited", "release", "continuity")


def reviewed(stage):
    return stage in ("release", "continuity")
