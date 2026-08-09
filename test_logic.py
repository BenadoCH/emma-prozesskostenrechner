import pandas as pd
from calculator import calculate

# Referenz aus der ursprünglichen Excel-Beispielrechnung.
steps = pd.DataFrame([
    {"Prozessschritt": "1", "Dauer je Durchlauf (Min.)": 0.10},
    {"Prozessschritt": "2", "Dauer je Durchlauf (Min.)": 0.25},
    {"Prozessschritt": "3", "Dauer je Durchlauf (Min.)": 0.10},
    {"Prozessschritt": "4", "Dauer je Durchlauf (Min.)": 0.40},
    {"Prozessschritt": "5", "Dauer je Durchlauf (Min.)": 0.10},
])
r = calculate(steps, 10_000, 60, 70, 0.70, 11_000, 5_000)
assert round(r.manual_hours_annual, 6) == 380
assert round(r.manual_cost_annual, 6) == 22_800
assert round(r.emma_hours_annual, 6) == 266
assert round(r.emma_cost_annual, 6) == round(542.2374429223744, 6)
assert round(r.capacity_usage, 6) == round(0.04337899543378995, 6)
assert round(r.remaining_capacity_hours, 6) == 5_866
assert round(r.comparable_processes_total, 6) == round(23.05263157894737, 6)

# Publikations-Standardwerte: leere Zeiten ergeben noch keine Kosten.
default_steps = pd.DataFrame([
    {"Prozessschritt": "Prozessschritt 1", "Dauer je Durchlauf (Min.)": 0.0},
    {"Prozessschritt": "Prozessschritt 2", "Dauer je Durchlauf (Min.)": 0.0},
    {"Prozessschritt": "Prozessschritt 3", "Dauer je Durchlauf (Min.)": 0.0},
])
d = calculate(default_steps, 10_000, 60, 70, 0.70, 11_000, 5_000)
assert d.manual_cost_annual == 0
assert d.emma_cost_annual == 0
assert d.capacity_usage == 0
print("Alle Berechnungstests erfolgreich.")

from calculator import DEFAULT_ANNUAL_LICENSE, DEFAULT_SETUP_COST
assert DEFAULT_ANNUAL_LICENSE == 11_000
assert DEFAULT_SETUP_COST == 5_000
