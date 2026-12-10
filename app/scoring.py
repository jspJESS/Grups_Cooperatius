"""Lògica de puntuació del test i generador de grups cooperatius per colors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .questions import (
    COLOR_ORDER,
    COLOR_PROFILES,
    MAX_SCORE_PER_COLOR,
    MAX_TOTAL_SCORE,
    QUESTION_IDS,
    QUESTIONS,
    ColorKey,
)


def validate_answers(answers: dict[str, int]) -> dict[str, int]:
    """Valida que hi hagi exactament les 48 preguntes amb valors enters d'1 a 4."""
    missing = [qid for qid in QUESTION_IDS if qid not in answers]
    if missing:
        raise ValueError(f"Falten respostes per a {len(missing)} preguntes.")

    extra = [qid for qid in answers if qid not in QUESTION_IDS]
    if extra:
        raise ValueError(f"Hi ha identificadors de pregunta desconeguts: {', '.join(extra[:5])}")

    cleaned: dict[str, int] = {}
    for qid in QUESTION_IDS:
        val = answers[qid]
        if isinstance(val, bool) or not isinstance(val, int) or val < 1 or val > 4:
            raise ValueError(f"La resposta de {qid} ha de ser un enter entre 1 i 4.")
        cleaned[qid] = val
    return cleaned


def compute_results(answers: dict[str, int]) -> dict[str, Any]:
    """Calcula puntuacions, percentatges (distribució i ocupació) i desglossament per color."""
    cleaned = validate_answers(answers)

    sums: dict[ColorKey, int] = {c: 0 for c in COLOR_ORDER}
    traits: dict[ColorKey, list[dict[str, Any]]] = {c: [] for c in COLOR_ORDER}

    for q in QUESTIONS:
        val = cleaned[q.id]
        for color, trait_label in q.colors.items():
            sums[color] += val
            traits[color].append(
                {
                    "question_id": q.id,
                    "trait": trait_label,
                    "question_text": q.text,
                    "value": val,
                }
            )

    return build_results_from_sums(sums=sums, traits=traits)


def build_results_from_sums(
    sums: dict[ColorKey, int],
    traits: dict[ColorKey, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Construeix l'objecte complet de resultats a partir de les sumes dels 4 colors."""
    normalized_sums: dict[ColorKey, int] = {c: int(sums[c]) for c in COLOR_ORDER}
    traits_map: dict[ColorKey, list[dict[str, Any]]] = traits or {c: [] for c in COLOR_ORDER}

    total_score = sum(normalized_sums.values())
    ranked = sorted(COLOR_ORDER, key=lambda c: (-normalized_sums[c], COLOR_ORDER.index(c)))
    predominant = ranked[0]
    secondary = ranked[1]

    top_score = normalized_sums[predominant]
    tied_top = [c for c in ranked if normalized_sums[c] == top_score]

    colors_summary: list[dict[str, Any]] = []
    for c in COLOR_ORDER:
        profile = COLOR_PROFILES[c]
        score = normalized_sums[c]
        share = (score / total_score) if total_score > 0 else 0.0
        occupancy = score / MAX_SCORE_PER_COLOR
        colors_summary.append(
            {
                "key": c,
                "name": profile.name,
                "hex_color": profile.hex_color,
                "score": score,
                "max_score": MAX_SCORE_PER_COLOR,
                "share": round(share, 6),
                "share_pct": round(share * 100, 1),
                "occupancy": round(occupancy, 6),
                "occupancy_pct": round(occupancy * 100, 1),
                "traits": traits_map[c],
            }
        )

    return {
        "sums": normalized_sums,
        "total_score": total_score,
        "total_occupancy": round(total_score / MAX_TOTAL_SCORE, 6),
        "total_occupancy_pct": round((total_score / MAX_TOTAL_SCORE) * 100, 1),
        "predominant_color": predominant,
        "secondary_color": secondary,
        "tied_top_colors": tied_top,
        "predominant_profile": _serialize_profile(predominant),
        "secondary_profile": _serialize_profile(secondary),
        "colors": colors_summary,
    }


def _serialize_profile(color: ColorKey) -> dict[str, Any]:
    p = COLOR_PROFILES[color]
    return {
        "key": p.key,
        "name": p.name,
        "hex_color": p.hex_color,
        "soft_bg": p.soft_bg,
        "border_color": p.border_color,
        "tagline": p.tagline,
        "description": p.description,
        "group_role": p.group_role,
        "strengths": list(p.strengths),
        "watch_out": p.watch_out,
    }


@dataclass
class _GroupBucket:
    index: int
    members: list[dict[str, Any]]

    def color_counts(self) -> dict[ColorKey, int]:
        counts: dict[ColorKey, int] = {c: 0 for c in COLOR_ORDER}
        for m in self.members:
            counts[m["predominant_color"]] += 1
        return counts


def generate_cooperative_groups(
    students: list[dict[str, Any]],
    group_size: int = 4,
    mode: str = "balanced",
) -> list[dict[str, Any]]:
    """
    Organitza els alumnes en grups cooperatius.
    - mode='balanced': màxima diversitat de colors (idealment 1 Vermell, 1 Groc, 1 Verd, 1 Blau).
    - mode='homogeneous': agrupa alumnes del mateix color predominant.
    """
    if not students:
        return []
    if group_size < 2 or group_size > 10:
        raise ValueError("La mida del grup ha d'estar entre 2 i 10 alumnes.")
    if mode not in ("balanced", "homogeneous"):
        raise ValueError("Mode no vàlid. Ha de ser 'balanced' o 'homogeneous'.")

    n = len(students)
    num_groups = max(1, round(n / group_size))
    # Evitem grups massa petits (d'1 sol alumne) quan n >= 2
    while num_groups > 1 and n // num_groups < 2:
        num_groups -= 1

    # Càlcul de capacitats màximes equilibrades per grup (diferència màxima d'1 alumne)
    base_cap, extra = divmod(n, num_groups)
    capacities = [base_cap + (1 if i < extra else 0) for i in range(num_groups)]
    buckets = [_GroupBucket(index=i + 1, members=[]) for i in range(num_groups)]

    if mode == "homogeneous":
        ordered = sorted(
            students,
            key=lambda s: (
                COLOR_ORDER.index(s["predominant_color"]),
                -s["sums"][s["predominant_color"]],
                s["student_name"].lower(),
            ),
        )
        idx = 0
        for b_idx, cap in enumerate(capacities):
            buckets[b_idx].members.extend(ordered[idx : idx + cap])
            idx += cap
        return [_format_group(b) for b in buckets]

    # Mode equilibrat: assignem primer els colors menys freqüents per repartir-los millor
    freq: dict[ColorKey, int] = {c: 0 for c in COLOR_ORDER}
    for s in students:
        freq[s["predominant_color"]] += 1

    ordered = sorted(
        students,
        key=lambda s: (
            freq[s["predominant_color"]],
            COLOR_ORDER.index(s["predominant_color"]),
            -s["sums"][s["predominant_color"]],
            s["student_name"].lower(),
        ),
    )

    for student in ordered:
        p_color: ColorKey = student["predominant_color"]
        s_color: ColorKey = student["secondary_color"]
        # Escollim el grup disponible amb menys membres d'aquest color predominant,
        # després menys membres totals, després menys membres del color secundari.
        candidates = [
            (i, b) for i, b in enumerate(buckets) if len(b.members) < capacities[i]
        ]
        _, best_bucket = min(
            candidates,
            key=lambda pair: (
                pair[1].color_counts()[p_color],
                len(pair[1].members),
                pair[1].color_counts()[s_color],
                pair[0],
            ),
        )
        best_bucket.members.append(student)

    return [_format_group(b) for b in buckets]


def _format_group(bucket: _GroupBucket) -> dict[str, Any]:
    counts = bucket.color_counts()
    distinct_colors = sum(1 for c in COLOR_ORDER if counts[c] > 0)
    members_sorted = sorted(
        bucket.members,
        key=lambda m: (COLOR_ORDER.index(m["predominant_color"]), m["student_name"].lower()),
    )
    return {
        "group_number": bucket.index,
        "name": f"Equip {bucket.index}",
        "size": len(members_sorted),
        "distinct_colors": distinct_colors,
        "color_counts": counts,
        "members": [
            {
                "id": m["id"],
                "student_name": m["student_name"],
                "class_group": m["class_group"],
                "predominant_color": m["predominant_color"],
                "secondary_color": m["secondary_color"],
                "sums": m["sums"],
            }
            for m in members_sorted
        ],
    }
