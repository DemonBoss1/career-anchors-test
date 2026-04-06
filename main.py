#!/usr/bin/env python3
"""
Главный модуль программы — точка входа.

Использование:
    python main.py           — интерактивный режим
    python main.py --demo    — демо-режим (автоматические ответы для тестирования)
"""

import sys
import random
from datetime import datetime

from constants import (
    SCHEIN_KEYS,
    SCHEIN_NORMS,
    MOTIVATION_KEYS,
)
from input_module import (
    get_management_level,
    run_schein_questionnaire,
    run_motivation_questionnaire,
    get_reflection_answer,
)
from calculation_module import (
    calculate_raw_scores,
    calculate_schein_stens,
    calculate_z_scores,
    calculate_motivation_levels,
    calculate_raw_scores_for_integral,
    SCHEIN_INTEGRAL,
)
from interpretation_module import (
    generate_general_summary,
)
from report_module import (
    generate_report,
)


def generate_demo_schein_answers() -> list[int]:
    """Сгенерировать демо-ответы для опросника Шейна (41 ответ)."""
    # Средние значения для демонстрации
    return [
        4, 3, 4, 3, 4, 4, 4, 4, 4, 3,  # 1-10
        4, 3, 4, 3, 4, 4, 4, 3, 4, 3,  # 11-20
        4, 4, 4, 3, 3, 4, 3, 3, 3, 3,  # 21-30
        4, 4, 4, 3, 3, 4, 3, 4, 3, 4,  # 31-40
        3,                               # 41
    ]


def generate_demo_motivation_answers() -> list[int]:
    """Сгенерировать демо-ответы для опросника мотивации (20 ответов)."""
    return [
        4, 4, 4, 3, 4, 4,  # 1-6 (карьерная интуиция)
        3, 3, 3, 4, 3, 3, 3,  # 7-13 (карьерная причастность)
        4, 4, 3, 4, 4, 4, 4,  # 14-20 (карьерная устойчивость)
    ]


def main(demo: bool = False):
    """Основной поток программы."""

    print("\n" + "═" * 60)
    print("  ПРОГРАММА ТЕСТИРОВАНИЯ КАРЬЕРНЫХ ОРИЕНТАЦИЙ")
    print("  (Э. Шейн + А. Ноэ)")
    print("═" * 60)

    # ── Шаг 1: Управленческий уровень ──
    if demo:
        mgmt_key = "specialist"
        mgmt_label = "Специалист"
        print(f"\n[DEMO] Управленческий уровень: {mgmt_label}")
    else:
        mgmt_key, mgmt_label = get_management_level()

    # ── Шаг 2: Опросник Шейна ──
    if demo:
        schein_answers = generate_demo_schein_answers()
        print("\n[DEMO] Заполнен опросник Шейна (41 вопрос)")
    else:
        schein_answers = run_schein_questionnaire()

    # ── Шаг 3: Опросник мотивации ──
    if demo:
        motivation_answers = generate_demo_motivation_answers()
        print("[DEMO] Заполнен опросник мотивации (20 вопросов)")
    else:
        motivation_answers = run_motivation_questionnaire()

    # ═══════════════════════════════════════
    # РАСЧЁТЫ
    # ═══════════════════════════════════════

    # Базовые шкалы Шейна
    schein_base_scores = calculate_raw_scores(schein_answers, SCHEIN_KEYS)

    # Стенайны + интегральные шкалы
    all_stens, schein_integral_scores = calculate_schein_stens(schein_base_scores)

    # Z-оценки (все шкалы: базовые + интегральные)
    all_scores_combined = {**schein_base_scores, **schein_integral_scores}
    z_scores = calculate_z_scores(all_scores_combined, SCHEIN_NORMS)

    # Мотивация
    motivation_raw, motivation_levels = calculate_motivation_levels(
        motivation_answers, mgmt_key
    )

    # ── Шаг 4: Общий вывод ──
    general_summary = generate_general_summary(
        all_stens,
        schein_integral_scores,
        motivation_levels,
        mgmt_label,
    )

    # ── Шаг 5: Рефлексия ──
    if demo:
        reflection = (
            "Наиболее важными для меня оказались вопросы, связанные с "
            "профессиональным развитием и балансом между карьерой и личной жизнью. "
            "Планирую сосредоточиться на углублении экспертизы в своей области."
        )
        print(f"\n[DEMO] Рефлексия: {reflection[:60]}...")
    else:
        reflection = get_reflection_answer()

    # ── Шаг 6: Генерация отчёта ──
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    filename = f"Career_Test_Result_{timestamp}.docx"

    print(f"\n📝 Генерация отчёта: {filename}")

    generate_report(
        schein_base_scores=schein_base_scores,
        schein_integral_scores=schein_integral_scores,
        all_stens=all_stens,
        z_scores=z_scores,
        motivation_raw=motivation_raw,
        motivation_levels=motivation_levels,
        mgmt_level_label=mgmt_label,
        general_summary=general_summary,
        reflection_text=reflection,
        output_path=filename,
    )

    print(f"✅ Отчёт сохранён: {filename}")

    # ── Краткая сводка в консоль ──
    print("\n" + "─" * 60)
    print("КРАТКАЯ СВОДКА")
    print("─" * 60)

    print("\nКарьерные ориентации (стенайны):")
    for scale_name, raw in schein_base_scores.items():
        sten = all_stens.get(scale_name, "?")
        print(f"  {scale_name:40s} {raw:3d}  →  {sten}")

    print("\nИнтегральные ориентации:")
    for scale_name, raw in schein_integral_scores.items():
        sten = all_stens.get(scale_name, "?")
        print(f"  {scale_name:40s} {raw:3d}  →  {sten}")

    print("\nМотивация к карьере:")
    for aspect, raw in motivation_raw.items():
        level = motivation_levels.get(aspect, "")
        print(f"  {aspect:30s} {raw:3d}  →  {level}")

    print("\n" + "═" * 60)
    print("  Тестирование завершено!")
    print("═" * 60)


if __name__ == "__main__":
    demo_mode = "--demo" in sys.argv
    main(demo=demo_mode)
