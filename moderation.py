import json
import re
from pathlib import Path


POLICY_PATH = Path(__file__).with_name("policy.json")


def load_policy(policy_path=None):
    path = Path(policy_path) if policy_path else POLICY_PATH
    with path.open("r", encoding="utf-8") as policy_file:
        return json.load(policy_file)


def _normalize(text):
    return re.sub(r"\s+", " ", text.strip().lower())


def _keyword_regex(keyword):
    normalized_keyword = _normalize(str(keyword))
    escaped_parts = [re.escape(part) for part in normalized_keyword.split(" ")]
    pattern = r"\s+".join(escaped_parts)
    return re.compile(rf"\b{pattern}\b")


def moderate_text(text, policy_path=None):
    normalized_text = _normalize(text)
    policy = load_policy(policy_path)
    matches = []
    weighted_hits = 0.0

    for category, config in policy.get("categories", {}).items():
        category_matched = False
        weight = float(config.get("weight", 1))

        for keyword in config.get("keywords", []):
            if not str(keyword).strip():
                continue

            if _keyword_regex(keyword).search(normalized_text):
                matches.append({"category": category, "keyword": str(keyword)})
                category_matched = True

        if category_matched:
            weighted_hits += weight

    if not matches:
        return {
            "verdict": "allowed",
            "confidence": 0.95,
            "reason": "sin violaciones de politica",
        }

    confidence = min(0.5 + 0.15 * weighted_hits, 0.99)
    rendered_matches = ", ".join(
        f"{match['keyword']} (categoria: {match['category']})" for match in matches[:3]
    )

    if len(matches) == 1:
        reason = f"contiene termino prohibido: {rendered_matches}"
    else:
        reason = f"contiene terminos prohibidos: {rendered_matches}"

    return {
        "verdict": "blocked",
        "confidence": round(float(confidence), 2),
        "reason": reason,
    }
