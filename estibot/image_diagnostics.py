"""Content-free image provider diagnostics; never retain provider text or keys."""
from __future__ import annotations


LABELS = {
    "provider_error": {"none", "other", "policy_rejection", "authentication", "rate_limit",
                       "quota", "invalid_request", "model_unavailable", "upstream"},
    "response_format": {"json", "non_json", "empty", "truncated", "unreadable"},
    "image_data_shape": {"missing", "not_array", "empty", "single", "multiple"},
    "image_field": {"missing", "base64", "url", "invalid_type", "invalid_item"},
    "image_error_stage": {"response_headers", "response_body", "response_shape", "image_field",
                          "encoded_size", "base64_decode", "image_size", "pixel_decode",
                          "pixel_bounds", "output_size", "connect", "request_write",
                          "connection_pool", "total_deadline", "prompt_truncated"},
}


def safe_fields(fields: object) -> dict:
    if type(fields) is not dict:
        return {}
    return {key: fields[key] for key, allowed in LABELS.items()
            if type(fields.get(key)) is str and fields[key] in allowed}


def describe(payload: object, status: int | None) -> dict:
    """Classify only error-envelope fields; never interpret the image prompt."""
    data = payload if type(payload) is dict else {}
    error = data.get("error")
    envelope = error if type(error) is dict else {}
    code = envelope.get("code") or envelope.get("type") or ""
    message = envelope.get("message") if envelope else error
    code = code.lower() if type(code) is str and len(code) <= 100 else ""
    message = message[:4096].lower() if type(message) is str else ""
    category = "other" if error is not None else "none"
    if code in {"content_policy_violation", "safety_violation", "moderation_blocked", "content_filter"} or any(
        phrase in message for phrase in ("safety system", "safety policy", "content policy", "content_policy_violation",
                                         "safety_violations", "内容审核", "安全审核")):
        category = "policy_rejection"
    elif code in {"insufficient_quota", "quota_exceeded", "insufficient_balance"} or any(
        phrase in message for phrase in ("insufficient quota", "insufficient balance", "余额不足", "配额不足")):
        category = "quota"
    elif status in {401, 403} or code in {"invalid_api_key", "authentication_error"}:
        category = "authentication"
    elif status == 429 or code in {"rate_limit_exceeded", "rate_limit_error"}:
        category = "rate_limit"
    elif code in {"model_not_found", "model_not_available", "unsupported_model"}:
        category = "model_unavailable"
    elif type(status) is int and status >= 500:
        category = "upstream"
    elif status == 400:
        category = "invalid_request"
    result = {"provider_error": category}
    images = data.get("data")
    result["image_data_shape"] = ("missing" if "data" not in data else "not_array" if type(images) is not list
                                  else "empty" if not images else "single" if len(images) == 1 else "multiple")
    if type(images) is list and len(images) == 1:
        item = images[0]
        result["image_field"] = ("invalid_item" if type(item) is not dict else
            "base64" if type(item.get("b64_json")) is str else "invalid_type" if "b64_json" in item else
            "url" if type(item.get("url")) is str else "missing")
    return result
