from __future__ import annotations

import pandas as pd
import streamlit as st

from calculator import DEFAULT_ANNUAL_LICENSE, DEFAULT_SETUP_COST, calculate
from pdf_report import build_pdf

ACCENT = "#DF6437"
INK = "#171717"

DEFAULT_STEPS = pd.DataFrame([
    {"Prozessschritt": "Prozessschritt 1", "Dauer je Durchlauf (Min.)": 0.0},
    {"Prozessschritt": "Prozessschritt 2", "Dauer je Durchlauf (Min.)": 0.0},
    {"Prozessschritt": "Prozessschritt 3", "Dauer je Durchlauf (Min.)": 0.0},
])

DEFAULTS = {
    "process_name": "Mein Prozess",
    "annual_runs": 10_000,
    "manual_rate": 60.0,
    "capacity_pct": 70,
    "time_factor_pct": 70,
    "annual_license": DEFAULT_ANNUAL_LICENSE,
    "setup_cost": DEFAULT_SETUP_COST,
}

st.set_page_config(
    page_title="EMMA Prozesspotenzialanalyse",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    f"""
    <style>
      :root {{ --accent:{ACCENT}; --ink:{INK}; --muted:#6b6b6b; --line:#e7e2de; --soft:#f8f6f4; }}
      .stApp {{ background:#ffffff; color:var(--ink); }}
      .block-container {{ max-width:1180px; padding-top:2.1rem; padding-bottom:3rem; }}
      h1,h2,h3 {{ letter-spacing:-0.025em; color:var(--ink); }}
      h1 {{ font-size:2.45rem !important; margin-bottom:.2rem !important; }}
      div[data-testid="stMetric"] {{
        border:1px solid var(--line); border-radius:16px; padding:16px 18px; background:#fff;
        box-shadow:0 1px 2px rgba(0,0,0,.025);
      }}
      div[data-testid="stMetricValue"] {{ font-size:1.75rem; letter-spacing:-.03em; }}
      div[data-testid="stMetricLabel"] {{ color:var(--muted); }}
      .hero-kicker {{ color:var(--accent); font-weight:700; font-size:.83rem; letter-spacing:.08em; text-transform:uppercase; }}
      .hero-copy {{ color:var(--muted); font-size:1.08rem; max-width:780px; margin-bottom:1.3rem; }}
      .section-card {{ border:1px solid var(--line); border-radius:18px; padding:1.15rem 1.25rem .8rem; background:#fff; }}
      .accent-card {{ background:#fbf5f1; border:1px solid #f0d8ca; border-radius:16px; padding:1rem 1.1rem; }}
      .eyebrow {{ color:var(--muted); font-size:.82rem; margin-bottom:.2rem; }}
      .big-number {{ font-weight:750; color:var(--ink); font-size:1.9rem; letter-spacing:-.035em; line-height:1.15; }}
      .orange {{ color:var(--accent); }}
      .small-note {{ color:var(--muted); font-size:.86rem; line-height:1.45; }}
      .footer-note {{ margin-top:1.5rem; padding-top:1rem; border-top:1px solid var(--line); color:var(--muted); font-size:.82rem; }}
      div.stButton > button, div.stDownloadButton > button {{ border-radius:10px; font-weight:650; min-height:2.65rem; }}
      div.stDownloadButton > button[kind="primary"] {{ background:var(--accent); border-color:var(--accent); color:white; }}
      div[data-testid="stDataFrame"] {{ border:1px solid var(--line); border-radius:12px; overflow:hidden; }}
      [data-testid="stExpander"] {{ border-color:var(--line); border-radius:12px; }}
      #MainMenu, footer {{ visibility:hidden; }}
    </style>
    """,
    unsafe_allow_html=True,
)


def reset_all() -> None:
    for key, value in DEFAULTS.items():
        st.session_state[key] = value
    st.session_state["steps"] = DEFAULT_STEPS.copy()
    st.session_state["editor_version"] = st.session_state.get("editor_version", 0) + 1


if "steps" not in st.session_state:
    st.session_state.steps = DEFAULT_STEPS.copy()
if "editor_version" not in st.session_state:
    st.session_state.editor_version = 0
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# Hero
st.markdown('<div class="hero-kicker">EMMA Prozesspotenzialanalyse</div>', unsafe_allow_html=True)
st.title("Was kostet Ihr Prozess - und was kann EMMA daraus machen?")
st.markdown(
    '<div class="hero-copy">Erfassen Sie einen wiederkehrenden Prozess in wenigen Schritten. Der Rechner zeigt das jährliche Einsparpotenzial und wie viel der verfügbaren EMMA-Kapazität dafür benötigt wird.</div>',
    unsafe_allow_html=True,
)

# Inputs
st.subheader("1. Prozess beschreiben")
name_col, runs_col, rate_col = st.columns([1.5, 1, 1])
with name_col:
    process_name = st.text_input("Prozessname", key="process_name")
with runs_col:
    annual_runs = st.number_input("Durchläufe pro Jahr", min_value=0, step=100, key="annual_runs")
with rate_col:
    manual_rate = st.number_input("Manueller Stundensatz (CHF)", min_value=0.0, step=1.0, key="manual_rate")

st.markdown('<div class="small-note">Tipp: Zerlegen Sie den Prozess in möglichst kleine, wiederkehrende Arbeitsschritte und erfassen Sie deren durchschnittliche Bearbeitungszeit.</div>', unsafe_allow_html=True)

# Prozessschritte bewusst mit fester Zeilenzahl editieren. Neue Zeilen werden über
# einen separaten Button ergänzt. Das vermeidet die instabile Kombination aus
# dynamischen Editor-Zeilen, internem Index und Streamlit-Reruns.
editor_key = f"steps_editor_{st.session_state.editor_version}"
edited_steps = st.data_editor(
    st.session_state.steps.reset_index(drop=True),
    num_rows="fixed",
    hide_index=True,
    use_container_width=True,
    key=editor_key,
    column_config={
        "Prozessschritt": st.column_config.TextColumn(
            "Prozessschritt", width="large", required=False
        ),
        "Dauer je Durchlauf (Min.)": st.column_config.NumberColumn(
            "Dauer je Durchlauf (Min.)",
            min_value=0.0,
            step=0.05,
            format="%.2f",
            required=False,
        ),
    },
)
# Den jeweils aktuellen Inhalt direkt sichern. Bei normalen Zelländerungen bleibt
# der Widget-Key unverändert; dadurch bleiben Fokus und Eingaben stabil.
st.session_state.steps = edited_steps.reset_index(drop=True).copy()

add_col, remove_col, _ = st.columns([1.25, 1.15, 3.4])
with add_col:
    add_step = st.button("+ Prozessschritt hinzufügen", use_container_width=True)
with remove_col:
    remove_step = st.button(
        "Letzten Schritt entfernen",
        use_container_width=True,
        disabled=len(edited_steps) <= 1,
    )

if add_step:
    next_no = len(edited_steps) + 1
    st.session_state.steps = pd.concat(
        [
            edited_steps.reset_index(drop=True),
            pd.DataFrame([
                {
                    "Prozessschritt": f"Prozessschritt {next_no}",
                    "Dauer je Durchlauf (Min.)": 0.0,
                }
            ]),
        ],
        ignore_index=True,
    )
    # Nur bei einer echten Strukturänderung erhält der Editor einen neuen Key.
    st.session_state.editor_version += 1
    st.rerun()

if remove_step:
    st.session_state.steps = edited_steps.iloc[:-1].reset_index(drop=True).copy()
    st.session_state.editor_version += 1
    st.rerun()

st.markdown(
    '<div class="small-note">Navigation im Tabellenfeld: Mit <b>Tab</b> wechseln Sie in die nächste Zelle. Neue Prozessschritte werden bewusst über den Button ergänzt, damit Eingaben und Reihenfolge stabil bleiben.</div>',
    unsafe_allow_html=True,
)

with st.expander("Annahmen für EMMA anpassen", expanded=False):
    c1, c2 = st.columns(2)
    with c1:
        capacity_pct = st.slider(
            "Produktive EMMA-Verfügbarkeit",
            min_value=10,
            max_value=100,
            step=1,
            key="capacity_pct",
            help="Anteil der 8'760 Jahresstunden, der produktiv für automatisierte Prozesse zur Verfügung steht. Standard: 70 %.",
        )
    with c2:
        time_factor_pct = st.slider(
            "EMMA-Zeitfaktor gegenüber manuell",
            min_value=10,
            max_value=120,
            step=1,
            key="time_factor_pct",
            help="70 % bedeutet: EMMA benötigt rechnerisch 70 % der manuellen Bearbeitungszeit. Standard: Faktor 0,7.",
        )

    c3, c4 = st.columns(2)
    with c3:
        annual_license = st.number_input(
            "EMMA-Lizenzkosten p.a. (CHF)",
            min_value=0.0,
            step=500.0,
            key="annual_license",
            help="Jährliche Lizenzkosten, die für die Modellrechnung zugrunde gelegt werden. Standard: CHF 11'000.",
        )
    with c4:
        setup_cost = st.number_input(
            "Einmalige Automatisierungskosten (CHF)",
            min_value=0.0,
            step=500.0,
            key="setup_cost",
            help="Einmaliger Aufwand für die Einrichtung und Automatisierung des betrachteten Prozesses. Standard: CHF 5'000.",
        )

    st.markdown(
        '<div class="small-note">Diese Werte können an das konkrete Angebot bzw. den erwarteten Automatisierungsaufwand angepasst werden und fliessen direkt in Einsparpotenzial, Ergebnis im ersten Jahr und Amortisation ein.</div>',
        unsafe_allow_html=True,
    )

result = calculate(
    edited_steps,
    int(annual_runs),
    float(manual_rate),
    float(capacity_pct),
    float(time_factor_pct) / 100.0,
    float(annual_license),
    float(setup_cost),
)

# Results
st.subheader("2. Potenzial auf einen Blick")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Manuelle Kosten p.a.", f"CHF {result.manual_cost_annual:,.0f}".replace(",", "’"))
k2.metric("EMMA-Kosten p.a.", f"CHF {result.emma_cost_annual:,.0f}".replace(",", "’"), help="Anteilig nach tatsächlich beanspruchter produktiver EMMA-Kapazität.")
k3.metric("Einsparpotenzial p.a.", f"CHF {result.annual_savings:,.0f}".replace(",", "’"), delta=f"{result.savings_pct:.1%}" if result.manual_cost_annual > 0 else None)
k4.metric("Kapazitätsverbrauch", f"{result.capacity_usage:.1%}")

if result.emma_hours_annual <= 0:
    st.info("Erfassen Sie bei mindestens einem Prozessschritt eine Bearbeitungszeit, um das Potenzial zu berechnen.")
elif result.capacity_usage <= 1:
    st.progress(min(result.capacity_usage, 1.0), text=f"Dieser Prozess beansprucht {result.capacity_usage:.1%} der produktiv verfügbaren EMMA-Kapazität.")
else:
    st.progress(1.0, text=f"Dieser Prozess benötigt {result.capacity_usage:.1%} der produktiv verfügbaren EMMA-Kapazität.")
    st.warning("Der Prozess überschreitet die eingestellte produktive Jahreskapazität. Für die reale Umsetzung wäre eine andere technische Auslegung zu prüfen.")

left, right = st.columns(2, gap="large")
with left:
    st.markdown("### Wirtschaftliches Potenzial")
    st.markdown(
        f"""
        <div class="accent-card">
          <div class="eyebrow">Jährliches Einsparpotenzial</div>
          <div class="big-number orange">CHF {result.annual_savings:,.0f}</div>
          <div class="small-note">Manuelle Prozesskosten minus anteilige EMMA-Kosten.</div>
        </div>
        """.replace(",", "’"),
        unsafe_allow_html=True,
    )
    a1, a2 = st.columns(2)
    a1.metric("Freigesetzte Arbeitszeit", f"{result.manual_hours_annual:,.0f} Std.".replace(",", "’"))
    a2.metric("Ergebnis im 1. Jahr", f"CHF {result.first_year_savings:,.0f}".replace(",", "’"), help="Nach anteiligen EMMA-Kosten und einmaligem Automatisierungsaufwand.")
    if result.payback_months is not None:
        st.caption(f"Rechnerische Amortisation des einmaligen Automatisierungsaufwands: ca. {result.payback_months:.1f} Monate.")

with right:
    st.markdown("### Leistungspotenzial")
    if result.comparable_processes_total is None:
        total_equiv = "–"
        additional_equiv = "–"
    else:
        total_equiv = f"{result.comparable_processes_total:.1f} ×"
        additional_equiv = f"{result.comparable_processes_additional:.1f} ×"
    b1, b2 = st.columns(2)
    b1.metric("Produktive Kapazität p.a.", f"{result.productive_capacity_hours:,.0f} Std.".replace(",", "’"))
    b2.metric("Verbleibende Kapazität", f"{result.remaining_capacity_hours:,.0f} Std.".replace(",", "’"), delta=f"{result.remaining_capacity_pct:.1%}" if result.emma_hours_annual > 0 else None)
    b3, b4 = st.columns(2)
    b3.metric("Vergleichbare Prozesse gesamt", total_equiv)
    b4.metric("Davon zusätzlich möglich", additional_equiv)
    st.caption("Die Vergleichszahl ist eine anschauliche Kapazitätsindikation bei identischem Zeitbedarf; reale Prozesse unterscheiden sich in Komplexität und Lastprofil.")

# Details
with st.expander("Detailberechnung anzeigen"):
    detail = result.steps[[
        "Prozessschritt",
        "Dauer je Durchlauf (Min.)",
        "Manuell: Std./Jahr",
        "Manuell: CHF/Jahr",
        "EMMA: Std./Jahr",
        "EMMA: CHF/Jahr",
    ]].copy()
    st.dataframe(
        detail,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Dauer je Durchlauf (Min.)": st.column_config.NumberColumn("Min./Durchlauf", format="%.2f"),
            "Manuell: Std./Jahr": st.column_config.NumberColumn("Manuell Std. p.a.", format="%.1f"),
            "Manuell: CHF/Jahr": st.column_config.NumberColumn("Manuell CHF p.a.", format="CHF %.0f"),
            "EMMA: Std./Jahr": st.column_config.NumberColumn("EMMA Std. p.a.", format="%.1f"),
            "EMMA: CHF/Jahr": st.column_config.NumberColumn("EMMA CHF p.a.", format="CHF %.0f"),
        },
    )

st.subheader("3. Ergebnis mitnehmen")
pdf_bytes = build_pdf(
    process_name=process_name or "Mein Prozess",
    annual_runs=int(annual_runs),
    manual_hourly_rate=float(manual_rate),
    productive_capacity_pct=float(capacity_pct),
    emma_time_factor=float(time_factor_pct) / 100.0,
    annual_license=float(annual_license),
    setup_cost=float(setup_cost),
    result=result,
)

safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in (process_name or "Mein_Prozess"))[:60]
d1, d2, spacer = st.columns([1.25, 1, 2.4])
with d1:
    st.download_button(
        "PDF-Analyse herunterladen",
        data=pdf_bytes,
        file_name=f"EMMA_Prozessanalyse_{safe_name}.pdf",
        mime="application/pdf",
        type="primary",
        use_container_width=True,
    )
with d2:
    st.button("Rechner zurücksetzen", on_click=reset_all, use_container_width=True)

st.markdown(
    '<div class="footer-note"><b>Hinweis:</b> Die Analyse ist eine unverbindliche Modellrechnung zur ersten Potenzialeinschätzung. Nicht monetär berücksichtigt sind u.a. höhere Prozessgeschwindigkeit, geringere Fehlerquote, bessere Nachvollziehbarkeit, Rüstzeiten, Unterbrüche und projektspezifische technische Rahmenbedingungen.<br><br><b>EMMA</b> - Automatisieren Sie nicht Arbeit. Schaffen Sie Kapazität.</div>',
    unsafe_allow_html=True,
)
