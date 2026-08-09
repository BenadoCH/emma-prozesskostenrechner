from __future__ import annotations

from dataclasses import dataclass
import pandas as pd

HOURS_PER_YEAR = 8760.0
DEFAULT_ANNUAL_LICENSE = 12_500.0
DEFAULT_SETUP_COST = 8_000.0


@dataclass(frozen=True)
class CalculationResult:
    steps: pd.DataFrame
    manual_minutes_per_run: float
    manual_hours_annual: float
    manual_cost_annual: float
    productive_capacity_hours: float
    emma_hourly_rate: float
    emma_hours_annual: float
    emma_cost_annual: float
    capacity_usage: float
    remaining_capacity_hours: float
    remaining_capacity_pct: float
    comparable_processes_total: float | None
    comparable_processes_additional: float | None
    annual_savings: float
    savings_pct: float
    first_year_cost: float
    first_year_savings: float
    payback_months: float | None


def calculate(
    steps: pd.DataFrame,
    annual_runs: int,
    manual_hourly_rate: float,
    productive_capacity_pct: float,
    emma_time_factor: float,
    annual_license: float = DEFAULT_ANNUAL_LICENSE,
    setup_cost: float = DEFAULT_SETUP_COST,
) -> CalculationResult:
    data = steps.copy()
    if "Prozessschritt" not in data.columns:
        data["Prozessschritt"] = ""
    if "Dauer je Durchlauf (Min.)" not in data.columns:
        data["Dauer je Durchlauf (Min.)"] = 0.0

    data["Prozessschritt"] = data["Prozessschritt"].fillna("").astype(str)
    data["Dauer je Durchlauf (Min.)"] = pd.to_numeric(
        data["Dauer je Durchlauf (Min.)"], errors="coerce"
    ).fillna(0.0).clip(lower=0.0)
    data = data[
        (data["Prozessschritt"].str.strip() != "")
        | (data["Dauer je Durchlauf (Min.)"] > 0)
    ].reset_index(drop=True)

    productive_capacity = max(productive_capacity_pct, 0.0) / 100.0
    capacity_hours = HOURS_PER_YEAR * productive_capacity
    emma_hourly_rate = annual_license / capacity_hours if capacity_hours > 0 else 0.0

    data["Manuell: Std./Jahr"] = data["Dauer je Durchlauf (Min.)"] / 60.0 * annual_runs
    data["Manuell: CHF/Jahr"] = data["Manuell: Std./Jahr"] * manual_hourly_rate
    data["EMMA: Min./Durchlauf"] = data["Dauer je Durchlauf (Min.)"] * emma_time_factor
    data["EMMA: Std./Jahr"] = data["Manuell: Std./Jahr"] * emma_time_factor
    data["EMMA: CHF/Jahr"] = data["EMMA: Std./Jahr"] * emma_hourly_rate

    manual_minutes = float(data["Dauer je Durchlauf (Min.)"].sum())
    manual_hours = float(data["Manuell: Std./Jahr"].sum())
    manual_cost = float(data["Manuell: CHF/Jahr"].sum())
    emma_hours = float(data["EMMA: Std./Jahr"].sum())
    emma_cost = float(data["EMMA: CHF/Jahr"].sum())

    usage = emma_hours / capacity_hours if capacity_hours > 0 else 0.0
    remaining_hours = max(capacity_hours - emma_hours, 0.0)
    remaining_pct = max(1.0 - usage, 0.0)

    if emma_hours > 0:
        comparable_total = capacity_hours / emma_hours
        comparable_additional = remaining_hours / emma_hours
    else:
        comparable_total = None
        comparable_additional = None

    annual_savings = manual_cost - emma_cost
    savings_pct = annual_savings / manual_cost if manual_cost > 0 else 0.0
    first_year_cost = emma_cost + setup_cost
    first_year_savings = manual_cost - first_year_cost
    payback_months = setup_cost / (annual_savings / 12.0) if annual_savings > 0 else None

    return CalculationResult(
        steps=data,
        manual_minutes_per_run=manual_minutes,
        manual_hours_annual=manual_hours,
        manual_cost_annual=manual_cost,
        productive_capacity_hours=capacity_hours,
        emma_hourly_rate=emma_hourly_rate,
        emma_hours_annual=emma_hours,
        emma_cost_annual=emma_cost,
        capacity_usage=usage,
        remaining_capacity_hours=remaining_hours,
        remaining_capacity_pct=remaining_pct,
        comparable_processes_total=comparable_total,
        comparable_processes_additional=comparable_additional,
        annual_savings=annual_savings,
        savings_pct=savings_pct,
        first_year_cost=first_year_cost,
        first_year_savings=first_year_savings,
        payback_months=payback_months,
    )
