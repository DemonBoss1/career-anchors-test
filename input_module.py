#!/usr/bin/env python3
"""
Модуль ввода данных для программы
«Карьерные ориентации» + «Мотивация к карьере»
"""

from constants import (
    SCHEIN_QUESTIONS,
    MOTIVATION_QUESTIONS,
    MANAGEMENT_LEVELS,
)


def get_int_input(prompt: str, min_val: int, max_val: int) -> int:
    """Запросить целое число в диапазоне [min_val, max_val]."""
    while True:
        raw = input(prompt).strip()
        if raw.isdigit():
            val = int(raw)
            if min_val <= val <= max_val:
                return val
        print(f"  ⚠ Введите число от {min_val} до {max_val}.")


def get_management_level() -> tuple[str, str]:
    """Запросить управленческий уровень. Возвращает (key, label)."""
    print("\n" + "=" * 60)
    print("Укажите Ваш текущий управленческий уровень:")
    print("=" * 60)
    for key, (_, label) in MANAGEMENT_LEVELS.items():
        print(f"  {key}. {label}")

    while True:
        choice = input("\nВаш выбор (1/2/3): ").strip()
        if choice in MANAGEMENT_LEVELS:
            return MANAGEMENT_LEVELS[choice]
        print("  ⚠ Введите 1, 2 или 3.")


def run_schein_questionnaire() -> list[int]:
    """
    Провести опросник Шейна (41 вопрос).
    Возвращает список ответов (1-индексация: answers[0] = ответ на вопрос 1).
    """
    total = len(SCHEIN_QUESTIONS)
    answers = []

    print("\n" + "=" * 60)
    print("ОПРОСНИК «КАРЬЕРНЫЕ ОРИЕНТАЦИИ» (Э. ШЕЙН)")
    print("=" * 60)
    print("\nОцените важность каждого утверждения по шкале:")
    print("  1 — совершенно не важно / совершенно не согласен")
    print("  2 — редко важно / не согласен")
    print("  3 — иногда важно / согласен в некоторой степени")
    print("  4 — важно / согласен")
    print("  5 — исключительно важно / совершенно согласен")
    print("-" * 60)

    # Часть 1: вопросы 1–21
    print("\n— Часть 1: Насколько важным является для Вас каждое утверждение? —\n")
    for i in range(21):
        q_num = i + 1
        ans = get_int_input(f"  [{q_num}/{total}] {SCHEIN_QUESTIONS[i]}\n  Ответ: ", 1, 5)
        answers.append(ans)

    # Часть 2: вопросы 22–41
    print("\n— Часть 2: Насколько Вы согласны с каждым утверждением? —\n")
    for i in range(21, 41):
        q_num = i + 1
        ans = get_int_input(f"  [{q_num}/{total}] {SCHEIN_QUESTIONS[i]}\n  Ответ: ", 1, 5)
        answers.append(ans)

    print("\n✅ Опросник Шейна завершён!")
    return answers


def run_motivation_questionnaire() -> list[int]:
    """
    Провести опросник мотивации к карьере (20 вопросов).
    Возвращает список ответов (1-индексация: answers[0] = ответ на вопрос 1).
    """
    total = len(MOTIVATION_QUESTIONS)
    answers = []

    print("\n" + "=" * 60)
    print("ОПРОСНИК МОТИВАЦИИ К КАРЬЕРЕ (А. Ноэ и др.)")
    print("=" * 60)
    print("\nОцените степень согласия по шкале:")
    print("  1 — в очень малой степени / очень редко")
    print("  5 — в очень большой степени / очень часто")
    print("-" * 60 + "\n")

    for i in range(total):
        q_num = i + 1
        ans = get_int_input(f"  [{q_num}/{total}] {MOTIVATION_QUESTIONS[i]}\n  Ответ: ", 1, 5)
        answers.append(ans)

    print("\n✅ Опросник мотивации завершён!")
    return answers


def get_reflection_answer() -> str:
    """Запросить рефлексивный ответ пользователя."""
    print("\n" + "=" * 60)
    print("РЕФЛЕКСИЯ")
    print("=" * 60)
    print("\nКакие вопросы для Вас лично оказались наиболее важными")
    print("в аспекте планирования Вашей карьеры?")
    print("(напишите несколько предложений, Enter — завершить ввод)")
    print("-" * 60)

    lines = []
    while True:
        line = input()
        if line.strip() == "" and lines:
            break
        lines.append(line)

    return " ".join(lines).strip()
