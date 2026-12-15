"""Validate structured learning payloads before any question is stored."""

import json


def extract_json_object(text: str) -> dict | None:
    if not isinstance(text, str):
        return None
    raw = text.strip()
    fenced = _unwrap_fence(raw)
    if fenced is not None:
        raw = fenced
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start == -1 or end <= start:
            return None
        try:
            value = json.loads(raw[start : end + 1])
        except json.JSONDecodeError:
            return None
    if not isinstance(value, dict):
        return None
    return value


def parse_quiz(text: str, expected_count: int) -> dict | None:
    payload = extract_json_object(text)
    if payload is None:
        return None
    questions = _questions(payload.get("questions"), expected_count, require_points=False)
    if questions is None:
        return None
    title = payload.get("title")
    if not isinstance(title, str) or not title.strip():
        title = "QCM"
    return {"title": title.strip()[:180], "questions": questions}


def parse_exam(text: str, expected_count: int) -> dict | None:
    payload = extract_json_object(text)
    if payload is None:
        return None
    questions = _questions(payload.get("questions"), expected_count, require_points=True)
    if questions is None:
        return None
    title = payload.get("title")
    if not isinstance(title, str) or not title.strip():
        title = "Examen blanc"
    return {"title": title.strip()[:180], "questions": questions}


def _questions(value, expected_count: int, require_points: bool):
    if not isinstance(value, list) or len(value) != expected_count:
        return None
    cleaned = []
    for item in value:
        parsed = _question(item, require_points)
        if parsed is None:
            return None
        cleaned.append(parsed)
    return cleaned


def _question(item, require_points: bool):
    if not isinstance(item, dict):
        return None
    prompt = item.get("prompt")
    choices = item.get("choices")
    correct = item.get("correct_index")
    explanation = item.get("explanation", "")
    if not isinstance(prompt, str) or not prompt.strip():
        return None
    if not isinstance(choices, list) or len(choices) != 4:
        return None
    if not all(isinstance(choice, str) and choice.strip() for choice in choices):
        return None
    if isinstance(correct, bool) or not isinstance(correct, int) or not 0 <= correct <= 3:
        return None
    if not isinstance(explanation, str):
        return None
    if "points" not in item:
        if require_points:
            return None
        points = 1
    else:
        points = item.get("points")
        if isinstance(points, bool) or not isinstance(points, int) or not 1 <= points <= 20:
            return None
    return {
        "prompt": prompt.strip(),
        "choices": [choice.strip() for choice in choices],
        "correct_index": correct,
        "explanation": explanation.strip(),
        "points": points,
    }


def _unwrap_fence(text: str) -> str | None:
    if not text.startswith("```"):
        return None
    lines = text.splitlines()
    if len(lines) < 3 or not lines[-1].strip().startswith("```"):
        return None
    return "\n".join(lines[1:-1]).strip()
