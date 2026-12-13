"""Rank the shop's curated associations, independent of product availability."""
import json
from pathlib import Path

from utils.helpers import date_digit_sum, get_zodiac_sign, reduction_path

DATA = Path(__file__).resolve().parents[1] / "data"


def _load(name):
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


INTENTIONS = _load("intention_crystals")
STONES = _load("crystal_details")
SIGNS = _load("zodiac_crystals")
NUMBERS = _load("numerology_crystals")
READINGS = _load("personality_mapping")
PAIRS = {key: row["crystals"] for key, row in READINGS.items()}
THEMES = {
    1: "independence", 2: "partnership", 3: "creativity", 4: "structure",
    5: "freedom", 6: "care", 7: "reflection", 8: "ambition", 9: "generosity",
    11: "intuition", 22: "building", 33: "compassion",
}


def birth_profile(birth):
    day_path = reduction_path(birth.day)
    full_path = reduction_path(date_digit_sum(birth))
    root, destiny = day_path[-1], full_path[-1]
    sign = get_zodiac_sign(birth)
    # Identical lists count once, even if their stones appear in reverse order.
    # Keep all labels so the reader can trace each part of the calculation.
    lists = {}
    for label, stones in (
        (sign, SIGNS[sign]),
        (f"Root {root}", NUMBERS[str(root)]),
        (f"Destiny {destiny}", NUMBERS[str(destiny)]),
        (f"Number pair {root} & {destiny}", PAIRS[f"{root},{destiny}"]),
    ):
        labels, _ = lists.setdefault(frozenset(stones), ([], stones))
        labels.append(label)
    groups = {" / ".join(labels): stones for labels, stones in lists.values()}
    return {
        "sign": sign, "root": root, "destiny": destiny,
        "day_path": day_path, "full_path": full_path,
        "root_theme": THEMES[root], "destiny_theme": THEMES[destiny],
        "personality": READINGS[f"{root},{destiny}"]["personality"],
        "groups": groups,
    }


def recommend(intention, birth=None, focus=""):
    guide = INTENTIONS[intention]
    choices = guide["choices"]
    profile = birth_profile(birth) if birth else None
    sources = {}
    if profile:
        for label, stones in profile["groups"].items():
            for stone in dict.fromkeys(stones):
                sources.setdefault(stone, []).append(label)

    def match(stone):
        return {"name": stone, "reasons": sources.get(stone, []), **STONES[stone]}

    # Rank by distinct lists. Use the goal-specific theme only to break ties,
    # never to manufacture an extra hit or overrule a stated preference.
    theme_pick = guide["by_destiny"][str(profile["destiny"])] if profile else None
    ranked = sorted(choices, key=lambda s: (
        s != focus, -len(sources.get(s, [])), s != theme_pick,
    ))
    primary = ranked[0]
    tied = [s for s in choices if len(sources.get(s, [])) == len(sources.get(primary, []))]
    if focus:
        basis = "focus"
    elif not profile:
        basis = "intention"
    elif len(tied) == 1:
        basis = "overlap"
    elif primary == theme_pick:
        basis = "theme"
    else:
        basis = "order"
    others = [s for s in sources if s not in choices]
    companion = max(others, key=lambda s: len(sources[s]), default=None)
    return {
        "intention": guide["label"],
        "basis": basis,
        "context": guide["context"][primary],
        "question": guide["questions"][str(profile["root"])] if profile else None,
        "tied": tied if basis in ("order", "theme") else [],
        "focus": choices.get(focus),
        "profile": profile,
        "primary": match(primary),
        "alternatives": [match(s) for s in ranked[1:]],
        "companion": match(companion) if companion else None,
    }
