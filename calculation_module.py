#!/usr/bin/env python3
"""
Модуль расчёта баллов, стенайнов и Z-оценок
"""

from constants import (
    SCHEIN_KEYS,
    SCHEIN_INTEGRAL,
    SCHEIN_STENS_5,
    SCHEIN_STENS_3,
    SCHEIN_STENS_INTEGRAL,
    SCHEIN_NORMS,
    MOTIVATION_KEYS,
    MOTIVATION_NORMS,
)


def calculate_raw_scores(answers: list[int], key: dict[str, list[int]]) -> dict[str, int]:
    """
    Рассчитать сырые баллы по ключу.
    answers — 0-индексированный список ответов.
    key — словарь {шкала: [номера_вопросов_1_индексация]}.
    """
    scores = {}
    for scale_name, items in key.items():
        total = sum(answers[i - 1] for i in items)  # i-1 → 0-индексация
        scores[scale_name] = total
    return scores


def sten_for_score(raw_score: int, table: dict[int, tuple[int, int]]) -> int | None:
    """
    Определить стенайн для данного сырого балла по таблице диапазонов.
    Возвращает стенайн (1–10) или None, если балл не попал ни в один диапазон.
    """
    for sten, (low, high) in table.items():
        if low <= raw_score <= high:
            return sten

    # Если не попали — найти ближайший диапазон
    all_ranges = [(low, high, sten) for sten, (low, high) in table.items()]
    all_ranges.sort(key=lambda x: x[0])

    if raw_score < all_ranges[0][0]:
        return all_ranges[0][2]
    if raw_score > all_ranges[-1][1]:
        return all_ranges[-1][2]

    return None


def calculate_schein_stens(
    base_scores: dict[str, int],
) -> tuple[dict[str, int], dict[str, int]]:
    """
    Рассчитать стенайны для базовых и интегральных шкал Шейна.
    Возвращает (all_stens, integral_scores).
    """
    all_stens = {}

    # Базовые шкалы
    stens_tables = {**SCHEIN_STENS_5, **SCHEIN_STENS_3}
    for scale_name, raw in base_scores.items():
        table = stens_tables.get(scale_name, {})
        sten = sten_for_score(raw, table)
        all_stens[scale_name] = sten if sten else "?"

    # Интегральные шкалы
    integral_scores = calculate_raw_scores_for_integral(base_scores, SCHEIN_INTEGRAL)
    for scale_name, raw in integral_scores.items():
        table = SCHEIN_STENS_INTEGRAL.get(scale_name, {})
        sten = sten_for_score(raw, table)
        all_stens[scale_name] = sten if sten else "?"

    return all_stens, integral_scores


def calculate_raw_scores_for_integral(
    base_scores: dict[str, int], integral_def: dict[str, list[str]]
) -> dict[str, int]:
    """Рассчитать сырые баллы интегральных шкал как сумму базовых."""
    result = {}
    for scale_name, components in integral_def.items():
        result[scale_name] = sum(base_scores.get(c, 0) for c in components)
    return result


def calculate_z_scores(
    scores: dict[str, int], norms: dict[str, tuple[float, float]]
) -> dict[str, float]:
    """
    Рассчитать Z-оценки: Z = (raw - M) / SD.
    """
    z_scores = {}
    for scale_name, raw in scores.items():
        if scale_name in norms:
            m, sd = norms[scale_name]
            z_scores[scale_name] = round((raw - m) / sd, 2) if sd > 0 else 0.0
    return z_scores


def determine_motivation_level(
    raw_score: int, aspect: str, mgmt_level: str
) -> str:
    """
    Определить уровень развития (низкий/средний/высокий)
    для аспекта мотивации с учётом управленческого уровня.
    """
    norms = MOTIVATION_NORMS.get(aspect, {}).get(mgmt_level, {})
    for level_name, (low, high) in norms.items():
        if low <= raw_score <= high:
            return level_name
    # Если не попали — определить по ближайшему
    sorted_levels = sorted(norms.items(), key=lambda x: x[1][0])
    if raw_score < sorted_levels[0][1][0]:
        return sorted_levels[0][0]
    return sorted_levels[-1][0]


def calculate_motivation_levels(
    motivation_answers: list[int], mgmt_level: str
) -> tuple[dict[str, int], dict[str, str]]:
    """
    Рассчитать сырые баллы и уровни мотивации.
    motivation_answers — 0-индексированный список ответов.
    """
    raw_scores = {}
    levels = {}

    for aspect, question_indices in MOTIVATION_KEYS.items():
        # question_indices — 1-индексация
        raw = sum(motivation_answers[i - 1] for i in question_indices)
        raw_scores[aspect] = raw
        levels[aspect] = determine_motivation_level(raw, aspect, mgmt_level)

    return raw_scores, levels
