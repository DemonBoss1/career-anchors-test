#!/usr/bin/env python3
"""
Flask Web UI для программы тестирования карьерных ориентаций.

Запуск:
    pip install flask
    python app.py
"""

import os
import io
from datetime import datetime
from flask import (
    Flask, render_template, request, session,
    redirect, url_for, flash, send_file
)

from constants import (
    SCHEIN_QUESTIONS,
    SCHEIN_KEYS,
    SCHEIN_NORMS,
    SCHEIN_INTERPRETATIONS,
    MOTIVATION_QUESTIONS,
    MOTIVATION_KEYS,
    MANAGEMENT_LEVELS,
)
from calculation_module import (
    calculate_raw_scores,
    calculate_schein_stens,
    calculate_z_scores,
    calculate_motivation_levels,
    SCHEIN_INTEGRAL,
)
from interpretation_module import (
    generate_general_summary,
    interpret_schein_scale,
    interpret_motivation_aspect,
    find_polydominant_anchors,
)
from report_module import generate_report

# ── Приложение ──
app = Flask(__name__)
app.secret_key = os.urandom(32)

SCHEIN_TOTAL = len(SCHEIN_QUESTIONS)
MOTIVATION_TOTAL = len(MOTIVATION_QUESTIONS)

# Базовые шкалы (без интегральных) для шаблона результатов
BASE_SCALES = list(SCHEIN_KEYS.keys())
INTEGRAL_SCALES = list(SCHEIN_INTEGRAL.keys())
MOTIVATION_ASPECTS = list(MOTIVATION_KEYS.keys())


def _step_context(current_step: int) -> dict:
    """Контекст для base.html (прогресс-бар)."""
    pct = int(current_step / 5 * 100)
    return {
        "show_progress": True,
        "current_step": current_step,
        "progress_pct": pct,
        "show_nav": True,
    }


def _sten_label(sten):
    """Текстовое описание стенайна для шаблона."""
    if not isinstance(sten, int):
        return "—"
    labels = {
        1: "Оч. низкий", 2: "Оч. низкий", 3: "Низкий",
        4: "Ниже среднего", 5: "Средний", 6: "Средний",
        7: "Выше среднего", 8: "Высокий", 9: "Высокий", 10: "Оч. высокий",
    }
    return labels.get(sten, "—")


def _sten_level_class(sten):
    """CSS-класс для подсветки стенайна."""
    if not isinstance(sten, int):
        return ""
    if sten >= 7:
        return "high"
    if sten <= 3:
        return "low"
    return "mid"


# Регистрируем фильтры для Jinja2
app.jinja_env.filters["sten_label"] = _sten_label
app.jinja_env.filters["sten_level_class"] = _sten_level_class


# ══════════════════════════════════════════════════
# Маршруты
# ══════════════════════════════════════════════════

@app.route("/", methods=["GET", "POST"])
def index():
    """Страница 1: выбор управленческого уровня."""
    if request.method == "POST":
        key = request.form.get("mgmt_level")
        if key not in MANAGEMENT_LEVELS:
            flash("Выберите управленческий уровень.", "error")
            return redirect(url_for("index"))

        session["mgmt_key"], session["mgmt_label"] = MANAGEMENT_LEVELS[key]
        return redirect(url_for("schein_page"))

    return render_template(
        "index.html",
        mgmt_levels=MANAGEMENT_LEVELS,
        show_progress=False,
        show_nav=False,
    )


@app.route("/schein", methods=["GET", "POST"])
def schein_page():
    """Страница 2: опросник Шейна (41 вопрос)."""
    if "mgmt_key" not in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        # Собираем ответы
        answers = {}
        all_ok = True
        for i in range(1, SCHEIN_TOTAL + 1):
            val = request.form.get(f"q{i}")
            if val and val.isdigit():
                answers[i] = int(val)
            else:
                all_ok = False

        if not all_ok:
            flash("Пожалуйста, ответьте на все вопросы.", "error")
            return render_template(
                "schein.html",
                questions=SCHEIN_QUESTIONS,
                answers=answers,
                **_step_context(2),
                prev_url="/",
                next_url=None,
            )

        session["schein_answers"] = answers
        return redirect(url_for("motivation_page"))

    # GET
    saved = session.get("schein_answers", {})
    return render_template(
        "schein.html",
        questions=SCHEIN_QUESTIONS,
        answers=saved,
        **_step_context(2),
        prev_url="/",
        next_url=None,
        demo_url="/demo",
    )


@app.route("/motivation", methods=["GET", "POST"])
def motivation_page():
    """Страница 3: опросник мотивации (20 вопросов)."""
    if "schein_answers" not in session:
        return redirect(url_for("schein_page"))

    if request.method == "POST":
        answers = {}
        all_ok = True
        for i in range(1, MOTIVATION_TOTAL + 1):
            val = request.form.get(f"q{i}")
            if val and val.isdigit():
                answers[i] = int(val)
            else:
                all_ok = False

        if not all_ok:
            flash("Пожалуйста, ответьте на все вопросы.", "error")
            return render_template(
                "motivation.html",
                questions=MOTIVATION_QUESTIONS,
                answers=answers,
                **_step_context(3),
                prev_url="/schein",
                next_url=None,
            )

        session["motivation_answers"] = answers
        return redirect(url_for("reflection_page"))

    saved = session.get("motivation_answers", {})
    return render_template(
        "motivation.html",
        questions=MOTIVATION_QUESTIONS,
        answers=saved,
        **_step_context(3),
        prev_url="/schein",
        next_url=None,
    )


@app.route("/reflection", methods=["GET", "POST"])
def reflection_page():
    """Страница 4: рефлексия."""
    if "motivation_answers" not in session:
        return redirect(url_for("motivation_page"))

    if request.method == "POST":
        session["reflection_text"] = request.form.get("reflection", "").strip()
        return redirect(url_for("results_page"))

    existing = session.get("reflection_text", "")
    return render_template(
        "reflection.html",
        existing_text=existing,
        **_step_context(4),
        prev_url="/motivation",
        next_url=None,
    )


@app.route("/results")
def results_page():
    """Страница 5: результаты."""
    if "motivation_answers" not in session:
        return redirect(url_for("motivation_page"))

    # Восстанавливаем данные из сессии
    mgmt_key = session["mgmt_key"]
    mgmt_label = session["mgmt_label"]
    schein_answers_list = [
        session["schein_answers"].get(i, 3) for i in range(1, SCHEIN_TOTAL + 1)
    ]
    motivation_answers_list = [
        session["motivation_answers"].get(i, 3) for i in range(1, MOTIVATION_TOTAL + 1)
    ]
    reflection_text = session.get("reflection_text", "")

    # Расчёты
    schein_base_scores = calculate_raw_scores(schein_answers_list, SCHEIN_KEYS)
    all_stens, schein_integral_scores = calculate_schein_stens(schein_base_scores)

    all_scores_combined = {**schein_base_scores, **schein_integral_scores}
    z_scores = calculate_z_scores(all_scores_combined, SCHEIN_NORMS)

    motivation_raw, motivation_levels = calculate_motivation_levels(
        motivation_answers_list, mgmt_key
    )

    general_summary = generate_general_summary(
        all_stens, schein_integral_scores, motivation_levels, mgmt_label
    )

    # Интерпретации для шаблона
    interpretations = {}
    for scale in BASE_SCALES + INTEGRAL_SCALES:
        sten = all_stens.get(scale, "?")
        interp = interpret_schein_scale(scale, sten)
        interpretations[scale] = interp.split(" [Уровень:")[0]

    motivation_interps = {}
    for aspect in MOTIVATION_ASPECTS:
        level = motivation_levels.get(aspect, "")
        motivation_interps[aspect] = interpret_motivation_aspect(aspect, level)

    # Доминирующий якорь
    dominant = find_polydominant_anchors(all_stens, tolerance=1)

    # Сохраняем для скачивания
    session["_report_data"] = {
        "schein_base_scores": schein_base_scores,
        "schein_integral_scores": schein_integral_scores,
        "all_stens": all_stens,
        "z_scores": z_scores,
        "motivation_raw": motivation_raw,
        "motivation_levels": motivation_levels,
        "mgmt_label": mgmt_label,
        "general_summary": general_summary,
        "reflection_text": reflection_text,
    }

    return render_template(
        "results.html",
        date_str=datetime.now().strftime("%d.%m.%Y %H:%M"),
        mgmt_label=mgmt_label,
        base_scales=BASE_SCALES,
        integral_scales=INTEGRAL_SCALES,
        schein_base=schein_base_scores,
        schein_integral=schein_integral_scores,
        all_stens=all_stens,
        z_scores=z_scores,
        dominant=dominant,
        interpretations=interpretations,
        motivation_aspects=MOTIVATION_ASPECTS,
        motivation_raw=motivation_raw,
        motivation_levels=motivation_levels,
        motivation_interps=motivation_interps,
        summary_lines=general_summary.split("\n"),
        reflection_text=reflection_text,
        show_progress=True,
        current_step=5,
        progress_pct=100,
        show_nav=False,
    )


@app.route("/download", methods=["POST"])
def download_report():
    """Генерация и скачивание .docx."""
    data = session.get("_report_data")
    if not data:
        flash("Сначала пройдите тестирование.", "error")
        return redirect(url_for("results_page"))

    # Генерируем .docx в памяти
    buf = io.BytesIO()
    generate_report(
        schein_base_scores=data["schein_base_scores"],
        schein_integral_scores=data["schein_integral_scores"],
        all_stens=data["all_stens"],
        z_scores=data["z_scores"],
        motivation_raw=data["motivation_raw"],
        motivation_levels=data["motivation_levels"],
        mgmt_level_label=data["mgmt_label"],
        general_summary=data["general_summary"],
        reflection_text=data["reflection_text"],
        output_path=buf,
    )
    buf.seek(0)

    filename = f"Career_Test_Result_{datetime.now().strftime('%Y-%m-%d_%H%M')}.docx"
    return send_file(
        buf,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        as_attachment=True,
        download_name=filename,
    )


@app.route("/demo")
def demo():
    """Автозаполнение демо-данными."""
    session["mgmt_key"] = "specialist"
    session["mgmt_label"] = "Специалист"

    # Демо-ответы Шейна (средние значения)
    scheine_demo = [
        4, 3, 4, 3, 4, 4, 4, 4, 4, 3,
        4, 3, 4, 3, 4, 4, 4, 3, 4, 3,
        4, 4, 4, 3, 3, 4, 3, 3, 3, 3,
        4, 4, 4, 3, 3, 4, 3, 4, 3, 4,
        3,
    ]
    session["schein_answers"] = {i + 1: v for i, v in enumerate(scheine_demo)}

    # Демо-ответы мотивации
    motivation_demo = [
        4, 4, 4, 3, 4, 4,
        3, 3, 3, 4, 3, 3, 3,
        4, 4, 3, 4, 4, 4, 4,
    ]
    session["motivation_answers"] = {i + 1: v for i, v in enumerate(motivation_demo)}

    session["reflection_text"] = (
        "Наиболее важными для меня оказались вопросы, связанные с "
        "профессиональным развитием и балансом между карьерой и личной жизнью."
    )

    return redirect(url_for("results_page"))


if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("  🎯 Карьерные ориентации — Web UI")
    print("  Откройте: http://127.0.0.1:5000")
    print("=" * 50 + "\n")
    app.run(debug=True, host="0.0.0.0", port=5000)
