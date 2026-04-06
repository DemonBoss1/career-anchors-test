#!/usr/bin/env python3
"""
Модуль текстовых интерпретаций результатов
"""

from constants import (
    SCHEIN_INTERPRETATIONS,
    MOTIVATION_INTERPRETATIONS,
    STEN_DESCRIPTIONS,
    SCHEIN_NORMS,
)


def interpret_schein_scale(scale_name: str, sten) -> str:
    """
    Получить текстовую интерпретацию для шкалы Шейна.
    sten — целое число (стенайн) или "?" если не определён.
    """
    base = SCHEIN_INTERPRETATIONS.get(scale_name, "")
    sten_label = STEN_DESCRIPTIONS.get(sten, "Не определено") if isinstance(sten, int) else sten

    level_note = ""
    if isinstance(sten, int):
        if sten >= 7:
            level_note = f" [Уровень: {sten_label}]"
        elif sten <= 3:
            level_note = f" [Уровень: {sten_label}]"

    return base + level_note


def interpret_motivation_aspect(aspect: str, level: str) -> str:
    """Получить текстовую интерпретацию для аспекта мотивации."""
    return MOTIVATION_INTERPRETATIONS.get(aspect, {}).get(level, "")


def find_dominant_anchor(all_stens: dict[str, int | str]) -> tuple[str, int | str]:
    """
    Найти доминирующий карьерный якорь (максимальный стенайн среди базовых 8 шкал).
    Возвращает (название_шкалы, стенайн).
    """
    # Только базовые шкалы (не интегральные)
    base_scales = [
        "Профессиональная компетентность",
        "Организаторская компетентность",
        "Автономия",
        "Стабильность места работы",
        "Служение",
        "Вызов",
        "Интеграция стилей жизни",
        "Предпринимательская креативность",
        "Стабильность места жительства",
    ]

    best_name = None
    best_sten = -1

    for scale in base_scales:
        sten = all_stens.get(scale, 0)
        if isinstance(sten, int) and sten > best_sten:
            best_sten = sten
            best_name = scale

    if best_name is None:
        return ("Не определено", "?")

    return (best_name, best_sten)


def find_polydominant_anchors(
    all_stens: dict[str, int | str], tolerance: int = 1
) -> list[tuple[str, int | str]]:
    """
    Найти все якоря, близкие к доминирующему (в пределах tolerance).
    """
    dominant_name, dominant_sten = find_dominant_anchor(all_stens)
    if not isinstance(dominant_sten, int):
        return [(dominant_name, dominant_sten)]

    result = []
    base_scales = [
        "Профессиональная компетентность",
        "Организаторская компетентность",
        "Автономия",
        "Стабильность места работы",
        "Служение",
        "Вызов",
        "Интеграция стилей жизни",
        "Предпринимательская креативность",
        "Стабильность места жительства",
    ]

    for scale in base_scales:
        sten = all_stens.get(scale, 0)
        if isinstance(sten, int) and abs(sten - dominant_sten) <= tolerance:
            result.append((scale, sten))

    return result


def generate_general_summary(
    all_stens: dict[str, int | str],
    integral_scores: dict[str, int],
    motivation_levels: dict[str, str],
    mgmt_level_label: str,
) -> str:
    """
    Сгенерировать общий вывод о карьерном потенциале.
    """
    # Найти доминирующий якорь и полидоминантные
    poly = find_polydominant_anchors(all_stens, tolerance=1)
    dominant_name, dominant_sten = poly[0]

    lines = []
    lines.append("ОБЩИЙ ВЫВОД О КАРЬЕРНОМ ПОТЕНЦИАЛЕ")
    lines.append("=" * 50)
    lines.append("")

    # Доминирующий якорь
    if len(poly) == 1:
        lines.append(
            f"Ваш ведущий карьерный якорь — «{dominant_name}» "
            f"(стенайн = {dominant_sten})."
        )
    else:
        names = [f"«{name}» ({sten})" for name, sten in poly]
        lines.append(
            f"У Вас наблюдается полидоминантность. "
            f"Наиболее выражены якоря: {', '.join(names)}."
        )

    lines.append("")

    # Интерпретация доминирующего
    interp = SCHEIN_INTERPRETATIONS.get(dominant_name, "")
    if interp:
        # Убираем суффикс уровня
        clean_interp = interp.split(" [Уровень:")[0]
        lines.append(clean_interp)
        lines.append("")

    # Интегральные ориентации
    lines.append("Интегральные ориентации:")
    for scale_name, score in integral_scores.items():
        sten = all_stens.get(scale_name, "?")
        lines.append(f"  • {scale_name}: {score} баллов (стенайн = {sten})")
    lines.append("")

    # Мотивация
    lines.append(f"Мотивация к карьере (уровень: {mgmt_level_label}):")
    for aspect, level in motivation_levels.items():
        level_label = level.capitalize()
        lines.append(f"  • {aspect}: {level_label}")
    lines.append("")

    # Рекомендации
    lines.append("Рекомендации:")
    lines.append(
        "  Основываясь на полученных результатах, рекомендуется "
        "учитывать доминирующие карьерные ориентации при выборе "
        "профессионального пути и развитии компетенций."
    )

    # Специфические рекомендации по мотивации
    for aspect, level in motivation_levels.items():
        if level == "низкий":
            if aspect == "Карьерная интуиция":
                lines.append(
                    "  • Рекомендуется более осознанно подойти к "
                    "планированию карьеры и оценке своих сильных сторон."
                )
            elif aspect == "Карьерная причастность":
                lines.append(
                    "  • Попробуйте найти точки соприкосновения между "
                    "личными целями и миссией организации."
                )
            elif aspect == "Карьерная устойчивость":
                lines.append(
                    "  • Развивайте стрессоустойчивость и навыки "
                    "решения проблем в условиях неопределённости."
                )

    return "\n".join(lines)
