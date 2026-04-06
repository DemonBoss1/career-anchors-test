#!/usr/bin/env python3
"""
Модуль генерации отчёта в формате .docx
"""

from datetime import datetime
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from constants import (
    SCHEIN_NORMS,
    SCHEIN_INTERPRETATIONS,
    MOTIVATION_INTERPRETATIONS,
)
from interpretation_module import (
    interpret_schein_scale,
    interpret_motivation_aspect,
    find_polydominant_anchors,
)


def _add_heading_styled(doc: Document, text: str, level: int = 1):
    """Добавить заголовок с единым стилем."""
    heading = doc.add_heading(text, level=level)
    for run in heading.runs:
        run.font.color.rgb = RGBColor(0x1A, 0x3C, 0x6E)
    return heading


def _add_table_with_style(doc: Document, headers: list[str], rows: list[list[str]]):
    """Добавить таблицу с заголовками."""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Заголовки
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.bold = True
                run.font.size = Pt(9)

    # Данные
    for r_idx, row_data in enumerate(rows):
        for c_idx, cell_text in enumerate(row_data):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = str(cell_text)
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(9)

    return table


def generate_report(
    schein_base_scores: dict[str, int],
    schein_integral_scores: dict[str, int],
    all_stens: dict[str, int | str],
    z_scores: dict[str, float],
    motivation_raw: dict[str, int],
    motivation_levels: dict[str, str],
    mgmt_level_label: str,
    general_summary: str,
    reflection_text: str,
    output_path: str,
):
    """
    Сгенерировать .docx файл с результатами.
    """
    doc = Document()

    # ── Заголовок ──
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
    run.bold = True
    run.font.size = Pt(16)
    run.font.color.rgb = RGBColor(0x1A, 0x3C, 0x6E)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run(
        "Карьерные ориентации (Э. Шейн, адаптация А.А. Жданович)\n"
        "Мотивация к карьере (А. Ноэ и др., адаптация Е.А. Могилёвкина)"
    )
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    doc.add_paragraph()  # spacer

    # Мета-информация
    meta = doc.add_paragraph()
    run = meta.add_run(f"Дата тестирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n")
    run.font.size = Pt(10)
    run = meta.add_run(f"Управленческий уровень: {mgmt_level_label}")
    run.font.size = Pt(10)

    doc.add_page_break()

    # ═══════════════════════════════════════════
    # РАЗДЕЛ 1: Карьерные ориентации Шейна
    # ═══════════════════════════════════════════
    _add_heading_styled(doc, "РАЗДЕЛ 1. ОПРОСНИК «КАРЬЕРНЫЕ ОРИЕНТАЦИИ» (Э. ШЕЙН)", level=1)

    # 1.1. Базовые шкалы
    _add_heading_styled(doc, "1.1. Базовые карьерные ориентации", level=2)

    headers = ["Шкала", "Сырой балл", "Стенайн", "Z-оценка", "Уровень"]
    rows = []
    for scale_name in [
        "Профессиональная компетентность",
        "Организаторская компетентность",
        "Автономия",
        "Стабильность места работы",
        "Служение",
        "Вызов",
        "Интеграция стилей жизни",
        "Предпринимательская креативность",
        "Стабильность места жительства",
    ]:
        raw = schein_base_scores.get(scale_name, "—")
        sten = all_stens.get(scale_name, "—")
        z = z_scores.get(scale_name, "—")
        sten_label = ""
        if isinstance(sten, int):
            sten_label = {
                1: "Оч. низкий", 2: "Оч. низкий", 3: "Низкий",
                4: "Ниже среднего", 5: "Средний", 6: "Средний",
                7: "Выше среднего", 8: "Высокий", 9: "Высокий", 10: "Оч. высокий",
            }.get(sten, "")
        elif sten == "?":
            sten_label = "—"
        rows.append([scale_name, str(raw), str(sten), str(z), sten_label])

    _add_table_with_style(doc, headers, rows)
    doc.add_paragraph()

    # 1.2. Интегральные шкалы
    _add_heading_styled(doc, "1.2. Интегральные ориентации", level=2)

    rows = []
    for scale_name in [
        "Ориентация на вертикальную карьеру",
        "Ориентация на горизонтальную карьеру",
        "Ориентация на условия",
    ]:
        raw = schein_integral_scores.get(scale_name, "—")
        sten = all_stens.get(scale_name, "—")
        z = z_scores.get(scale_name, "—")
        rows.append([scale_name, str(raw), str(sten), str(z)])

    _add_table_with_style(doc, ["Шкала", "Сырой балл", "Стенайн", "Z-оценка"], rows)
    doc.add_paragraph()

    # 1.3. Доминирующий якорь
    _add_heading_styled(doc, "1.3. Доминирующий карьерный якорь", level=2)
    poly = find_polydominant_anchors(all_stens, tolerance=1)

    if len(poly) == 1:
        name, sten = poly[0]
        doc.add_paragraph(
            f"Ваш ведущий карьерный якорь — «{name}» (стенайн = {sten})."
        )
    else:
        names_str = ", ".join(f"«{n}» ({s})" for n, s in poly)
        doc.add_paragraph(
            f"Полидоминантность. Наиболее выражены: {names_str}."
        )

    # 1.4. Интерпретации
    _add_heading_styled(doc, "1.4. Интерпретация шкал", level=2)

    for scale_name in [
        "Профессиональная компетентность",
        "Организаторская компетентность",
        "Автономия",
        "Стабильность места работы",
        "Служение",
        "Вызов",
        "Интеграция стилей жизни",
        "Предпринимательская креативность",
        "Стабильность места жительства",
        "Ориентация на вертикальную карьеру",
        "Ориентация на горизонтальную карьеру",
        "Ориентация на условия",
    ]:
        sten = all_stens.get(scale_name, "?")
        interp = interpret_schein_scale(scale_name, sten)
        # Убираем суффикс [Уровень: ...] для отчёта
        clean_interp = interp.split(" [Уровень:")[0]

        p = doc.add_paragraph()
        run = p.add_run(f"{scale_name} ")
        run.bold = True
        run.font.size = Pt(10)
        run = p.add_run(f"(стенайн = {sten})")
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

        p2 = doc.add_paragraph(clean_interp)
        p2.paragraph_format.space_after = Pt(6)
        for run in p2.runs:
            run.font.size = Pt(10)

    doc.add_page_break()

    # ═══════════════════════════════════════════
    # РАЗДЕЛ 2: Мотивация к карьере
    # ═══════════════════════════════════════════
    _add_heading_styled(doc, "РАЗДЕЛ 2. ОПРОСНИК МОТИВАЦИИ К КАРЬЕРЕ (А. НОЭ)", level=1)

    headers = ["Аспект", "Балл", "Уровень", "Интерпретация"]
    rows = []
    for aspect in ["Карьерная интуиция", "Карьерная причастность", "Карьерная устойчивость"]:
        raw = motivation_raw.get(aspect, "—")
        level = motivation_levels.get(aspect, "—")
        interp = interpret_motivation_aspect(aspect, level)
        # Сокращаем интерпретацию для таблицы (первое предложение)
        short_interp = interp.split(".")[0] + "." if interp else ""
        rows.append([aspect, str(raw), level.capitalize(), short_interp])

    _add_table_with_style(doc, headers, rows)
    doc.add_paragraph()

    # Полные интерпретации
    _add_heading_styled(doc, "2.1. Подробные интерпретации", level=2)
    for aspect in ["Карьерная интуиция", "Карьерная причастность", "Карьерная устойчивость"]:
        level = motivation_levels.get(aspect, "")
        interp = interpret_motivation_aspect(aspect, level)

        p = doc.add_paragraph()
        run = p.add_run(f"{aspect} — ")
        run.bold = True
        run.font.size = Pt(10)
        run = p.add_run(f"уровень: {level.capitalize()}")
        run.font.size = Pt(10)

        p2 = doc.add_paragraph(interp)
        p2.paragraph_format.space_after = Pt(6)
        for run in p2.runs:
            run.font.size = Pt(10)

    doc.add_page_break()

    # ═══════════════════════════════════════════
    # РАЗДЕЛ 3: Общий вывод
    # ═══════════════════════════════════════════
    _add_heading_styled(doc, "РАЗДЕЛ 3. ОБЩИЙ ВЫВОД О КАРЬЕРНОМ ПОТЕНЦИАЛЕ", level=1)

    for line in general_summary.split("\n"):
        if line.startswith("=" * 10):
            continue
        if line.strip():
            p = doc.add_paragraph(line.strip())
            for run in p.runs:
                run.font.size = Pt(11)

    doc.add_page_break()

    # ═══════════════════════════════════════════
    # РАЗДЕЛ 4: Рефлексия
    # ═══════════════════════════════════════════
    _add_heading_styled(doc, "РАЗДЕЛ 4. РЕФЛЕКСИЯ", level=1)

    p = doc.add_paragraph()
    run = p.add_run("Вопрос: ")
    run.bold = True
    run.font.size = Pt(11)
    run = p.add_run(
        "Какие вопросы для Вас лично оказались наиболее важными "
        "в аспекте планирования Вашей карьеры?"
    )
    run.font.size = Pt(11)

    if reflection_text:
        p2 = doc.add_paragraph()
        run = p2.add_run("Ответ: ")
        run.bold = True
        run.font.size = Pt(11)
        run = p2.add_run(reflection_text)
        run.font.size = Pt(11)
    else:
        doc.add_paragraph("(ответ не предоставлен)")

    # Сохранение
    doc.save(output_path)
    return output_path
