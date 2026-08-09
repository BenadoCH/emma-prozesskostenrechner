from __future__ import annotations

from datetime import date
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from calculator import CalculationResult

ACCENT = colors.HexColor("#DF6437")
INK = colors.HexColor("#171717")
MUTED = colors.HexColor("#6B6B6B")
LIGHT = colors.HexColor("#F7F5F3")
LINE = colors.HexColor("#E6E2DE")
GREEN = colors.HexColor("#2E7D5A")
RED = colors.HexColor("#B4453F")


def _chf(value: float) -> str:
    return f"CHF {value:,.0f}".replace(",", "'")


def _hours(value: float) -> str:
    return f"{value:,.0f} h".replace(",", "'")


def _pct(value: float) -> str:
    return f"{value:.1%}"


def _metric_card(label: str, value: str, note: str = "", value_color=INK):
    content = [
        [Paragraph(label, ParagraphStyle("metric_label", fontName="Helvetica", fontSize=8.5, textColor=MUTED, leading=10))],
        [Paragraph(value, ParagraphStyle("metric_value", fontName="Helvetica-Bold", fontSize=18, textColor=value_color, leading=21))],
    ]
    if note:
        content.append([Paragraph(note, ParagraphStyle("metric_note", fontName="Helvetica", fontSize=7.8, textColor=MUTED, leading=9.5))])
    table = Table(content, colWidths=[82 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("BOX", (0, 0), (-1, -1), 0.6, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
    ]))
    return table


def _page(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setFillColor(ACCENT)
    canvas.rect(0, h - 5 * mm, w, 5 * mm, stroke=0, fill=1)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.setFillColor(INK)
    canvas.drawString(18 * mm, h - 15 * mm, "EMMA | Prozesspotenzialanalyse")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(w - 18 * mm, 12 * mm, f"emma-solutions.ch  |  Seite {doc.page}")
    canvas.restoreState()


def build_pdf(
    process_name: str,
    annual_runs: int,
    manual_hourly_rate: float,
    productive_capacity_pct: float,
    emma_time_factor: float,
    annual_license: float,
    setup_cost: float,
    result: CalculationResult,
) -> bytes:
    out = BytesIO()
    doc = BaseDocTemplate(
        out,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=22 * mm,
        bottomMargin=18 * mm,
        title=f"EMMA Prozesspotenzialanalyse - {process_name}",
        author="emma SOLUTIONS",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="main", frames=frame, onPage=_page)])

    styles = getSampleStyleSheet()
    title = ParagraphStyle("title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=25, leading=29, textColor=INK, alignment=TA_LEFT, spaceAfter=3 * mm)
    subtitle = ParagraphStyle("subtitle", parent=styles["BodyText"], fontName="Helvetica", fontSize=11, leading=15, textColor=MUTED, spaceAfter=7 * mm)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=14, leading=17, textColor=INK, spaceBefore=4 * mm, spaceAfter=3 * mm)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=INK)
    small = ParagraphStyle("small", parent=body, fontSize=8, leading=11, textColor=MUTED)

    story = []
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph("Ihr Prozess. Ihr Potenzial.", title))
    story.append(Paragraph(
        f"Prozesspotenzialanalyse für <b>{process_name}</b> - erstellt am {date.today().strftime('%d.%m.%Y')}.", subtitle
    ))

    # Highlight metrics
    savings_color = GREEN if result.annual_savings >= 0 else RED
    first_year_color = GREEN if result.first_year_savings >= 0 else RED
    row1 = Table([
        [_metric_card("Einsparpotenzial p.a.", _chf(result.annual_savings), f"{_pct(result.savings_pct)} gegenüber manueller Ausführung", savings_color),
         _metric_card("Freigesetzte Arbeitszeit", _hours(result.manual_hours_annual), "manueller Aufwand pro Jahr")]
    ], colWidths=[85 * mm, 85 * mm], hAlign="LEFT")
    row1.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 0), ("RIGHTPADDING", (0,0), (-1,-1), 3)]))
    story.append(row1)
    story.append(Spacer(1, 3 * mm))
    cap_note = "der produktiv verfügbaren EMMA-Kapazität"
    first_note = "inkl. einmaliger Automatisierung"
    row2 = Table([
        [_metric_card("Kapazitätsverbrauch", _pct(result.capacity_usage), cap_note, ACCENT),
         _metric_card("Ergebnis im 1. Jahr", _chf(result.first_year_savings), first_note, first_year_color)]
    ], colWidths=[85 * mm, 85 * mm], hAlign="LEFT")
    row2.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 0), ("RIGHTPADDING", (0,0), (-1,-1), 3)]))
    story.append(row2)

    story.append(Paragraph("Kostenvergleich", h2))
    max_cost = max(result.manual_cost_annual, result.emma_cost_annual, 1.0)
    manual_w = max(8, 112 * result.manual_cost_annual / max_cost)
    emma_w = max(8, 112 * result.emma_cost_annual / max_cost)
    chart_data = [
        [Paragraph("Manuell", body), Table([[""]], colWidths=[manual_w * mm], rowHeights=[5 * mm], style=[("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#313131"))]), Paragraph(_chf(result.manual_cost_annual), body)],
        [Paragraph("EMMA", body), Table([[""]], colWidths=[emma_w * mm], rowHeights=[5 * mm], style=[("BACKGROUND", (0,0), (-1,-1), ACCENT)]), Paragraph(_chf(result.emma_cost_annual), body)],
    ]
    chart = Table(chart_data, colWidths=[22 * mm, 115 * mm, 32 * mm], rowHeights=[8 * mm, 8 * mm])
    chart.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("LEFTPADDING", (0,0), (-1,-1), 0),
        ("RIGHTPADDING", (0,0), (-1,-1), 2),
    ]))
    story.append(chart)
    story.append(Paragraph("Die EMMA-Kosten entsprechen dem Anteil der Jahreslizenz, den dieser Prozess bei der eingestellten produktiven Verfügbarkeit tatsächlich beansprucht.", small))

    story.append(Paragraph("Leistungspotenzial", h2))
    if result.comparable_processes_total is None:
        performance_text = "Sobald Bearbeitungszeiten erfasst sind, zeigt die Analyse, wie viel produktive EMMA-Kapazität dieser Prozess benötigt und welches Potenzial für weitere Prozesse verbleibt."
    elif result.capacity_usage <= 1:
        performance_text = (
            f"Dieser Prozess benötigt <b>{_hours(result.emma_hours_annual)}</b> EMMA-Zeit pro Jahr und beansprucht damit "
            f"<b>{_pct(result.capacity_usage)}</b> der produktiv verfügbaren Kapazität. Es verbleiben "
            f"<b>{_hours(result.remaining_capacity_hours)}</b> ({_pct(result.remaining_capacity_pct)}). Rechnerisch entspricht die "
            f"Gesamtkapazität rund <b>{result.comparable_processes_total:.1f} vergleichbaren Prozessen</b>."
        )
    else:
        performance_text = (
            f"Der Prozess benötigt <b>{_pct(result.capacity_usage)}</b> der eingestellten produktiven Kapazität und überschreitet damit die Jahreskapazität. "
            "Für diesen Prozess wären eine Aufteilung, zusätzliche Kapazität oder eine andere technische Auslegung zu prüfen."
        )
    story.append(KeepTogether([
        Paragraph(performance_text, body),
        Spacer(1, 3 * mm),
        Table([
            ["Produktive EMMA-Kapazität", _hours(result.productive_capacity_hours)],
            ["EMMA-Zeitbedarf dieses Prozesses", _hours(result.emma_hours_annual)],
            ["Verbleibende produktive Kapazität", _hours(result.remaining_capacity_hours)],
        ], colWidths=[95 * mm, 72 * mm], style=[
            ("BACKGROUND", (0,0), (-1,-1), LIGHT),
            ("TEXTCOLOR", (0,0), (-1,-1), INK),
            ("FONTNAME", (0,0), (0,-1), "Helvetica-Bold"),
            ("FONTNAME", (1,0), (1,-1), "Helvetica"),
            ("FONTSIZE", (0,0), (-1,-1), 9),
            ("GRID", (0,0), (-1,-1), 0.4, LINE),
            ("TOPPADDING", (0,0), (-1,-1), 6),
            ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ])
    ]))

    story.append(Paragraph("Annahmen", h2))
    assumptions = [
        ["Durchläufe p.a.", f"{annual_runs:,}".replace(",", "'")],
        ["Manueller Stundensatz", _chf(manual_hourly_rate)],
        ["Produktive EMMA-Verfügbarkeit", f"{productive_capacity_pct:.0f}%"],
        ["EMMA-Zeitfaktor", f"{emma_time_factor:.2f}"],
        ["Jahreslizenz", _chf(annual_license)],
        ["Einmalige Automatisierung", _chf(setup_cost)],
    ]
    assumption_table = Table(assumptions, colWidths=[90 * mm, 77 * mm])
    assumption_table.setStyle(TableStyle([
        ("LINEBELOW", (0,0), (-1,-2), 0.4, LINE),
        ("FONTNAME", (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME", (1,0), (1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), 8.5),
        ("TEXTCOLOR", (0,0), (-1,-1), INK),
        ("TOPPADDING", (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
    ]))
    story.append(assumption_table)

    story.append(Paragraph("Prozessschritte", h2))
    detail = [["Prozessschritt", "Min./Durchlauf", "Manuell h p.a.", "EMMA h p.a."]]
    for _, r in result.steps.iterrows():
        detail.append([
            Paragraph(str(r["Prozessschritt"]), small),
            f"{float(r['Dauer je Durchlauf (Min.)']):.2f}",
            f"{float(r['Manuell: Std./Jahr']):,.1f}".replace(",", "'"),
            f"{float(r['EMMA: Std./Jahr']):,.1f}".replace(",", "'"),
        ])
    if len(detail) == 1:
        detail.append(["Noch keine Zeiten erfasst", "0.00", "0.0", "0.0"])
    details_table = Table(detail, colWidths=[87 * mm, 28 * mm, 28 * mm, 28 * mm], repeatRows=1)
    details_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), INK),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), 7.8),
        ("ALIGN", (1,1), (-1,-1), "RIGHT"),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, LIGHT]),
        ("GRID", (0,0), (-1,-1), 0.35, LINE),
        ("TOPPADDING", (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
    ]))
    story.append(details_table)
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph(
        "Hinweis: Diese Modellrechnung dient einer ersten Potenzialeinschätzung. Nicht monetär berücksichtigt sind u.a. Prozessbeschleunigung, geringere Fehlerquoten, bessere Nachvollziehbarkeit, Rüstzeiten, Unterbrüche sowie projektspezifische technische Rahmenbedingungen.",
        small,
    ))

    doc.build(story)
    return out.getvalue()
