"""Shared utilities for Sri Lanka Power Management Study notebooks.

Zero external dependencies beyond Python stdlib + pandas/numpy/matplotlib/seaborn.
"""

from __future__ import annotations

import glob
import os
import re
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Generation source columns in Cleaned Data/Load Curve/
GEN_SOURCES = [
    "Coal",
    "Thermal-Oil",
    "Major Hydro",
    "SPP Minihydro",
    "Wind",
    "Solar",
    "SPP Biomass",
]

SOURCE_COLORS = {
    "Coal": "#4a4e69",
    "Thermal-Oil": "#d62828",
    "Major Hydro": "#0077b6",
    "SPP Minihydro": "#48cae4",
    "Wind": "#2a9d8f",
    "Solar": "#f4a261",
    "SPP Biomass": "#606c38",
}


def set_plot_style() -> None:
    """Apply consistent publication-grade matplotlib styling across all notebooks."""
    plt.rcParams.update(
        {
            "figure.figsize": (11, 5.2),
            "figure.dpi": 110,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linestyle": "--",
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 11,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "legend.frameon": True,
            "legend.framealpha": 0.9,
            "legend.fontsize": 9.5,
        }
    )


def save_fig(fig: plt.Figure, filename: str, takeaway: str = "", fig_dir: str | Path = "figures") -> Path:
    """Add optional one-line takeaway footer, save figure to Notebooks/figures/, and return path."""
    out_dir = Path(fig_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if takeaway:
        fig.text(
            0.01,
            -0.02,
            f"Takeaway: {takeaway}",
            fontsize=9.5,
            style="italic",
            color="#333333",
            ha="left",
            va="top",
        )
    out_path = out_dir / filename
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    return out_path


def _parse_yaml_scalar(raw: str) -> Any:
    """Parse a scalar YAML value (bool, int, float, list, or stripped string)."""
    s = raw.strip()
    if not s:
        return ""
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_parse_yaml_scalar(part) for part in inner.split(",")]
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"[+-]?\d+", s):
        return int(s)
    if re.fullmatch(r"[+-]?(\d+\.\d*|\.\d+)([eE][+-]?\d+)?", s):
        return float(s)
    return s


def _strip_yaml_comment(line: str) -> str:
    """Remove trailing # comment outside quotes."""
    in_single = False
    in_double = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            return line[:idx]
    return line


def load_assumptions(path: str | Path = "assumptions.yaml") -> dict[str, Any]:
    """Load nested key-value assumptions from YAML without external PyYAML dependency."""
    text = Path(path).read_text(encoding="utf-8")
    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]

    for raw_line in text.splitlines():
        cleaned = _strip_yaml_comment(raw_line).rstrip()
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        line = cleaned.strip()
        if ":" not in line:
            continue
        key, val_part = line.split(":", 1)
        key = key.strip()
        val_part = val_part.strip()

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]

        if val_part == "":
            child: dict[str, Any] = {}
            parent[key] = child
            stack.append((indent, child))
        else:
            parent[key] = _parse_yaml_scalar(val_part)
    return root


def assumptions_to_dataframe(assumptions: dict[str, Any]) -> pd.DataFrame:
    """Flatten assumptions.yaml into a tidy DataFrame for display and reporting."""
    rows = []
    for section, items in assumptions.items():
        if not isinstance(items, dict):
            continue
        for param, meta in items.items():
            if not isinstance(meta, dict) or "value" not in meta:
                continue
            rows.append(
                {
                    "Section": section,
                    "Parameter": param,
                    "Value": meta.get("value"),
                    "Unit": meta.get("unit", ""),
                    "Low": meta.get("low", ""),
                    "High": meta.get("high", ""),
                    "Confidence": meta.get("confidence", ""),
                    "Source": meta.get("source", ""),
                }
            )
    return pd.DataFrame(rows)


def find_project_root(start: str | Path | None = None) -> Path:
    """Locate repository root containing 'Cleaned Data'."""
    cur = Path(start or Path.cwd()).resolve()
    for candidate in [cur, cur.parent, cur.parent.parent]:
        if (candidate / "Cleaned Data").is_dir():
            return candidate
    raise FileNotFoundError("Could not locate 'Cleaned Data/' directory from working directory.")


def load_load_curve(project_root: Path | None = None, clip_negative: bool = True) -> pd.DataFrame:
    """Load and concatenate all 15-min Load Curve CSVs with calendar & day-type metadata."""
    root = project_root or find_project_root()
    files = sorted(glob.glob(str(root / "Cleaned Data" / "Load Curve" / "*.csv")))
    if not files:
        raise FileNotFoundError("No CSV files found in Cleaned Data/Load Curve/")
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df["DateTime"] = pd.to_datetime(df["DateTime"])
    df = df.sort_values("DateTime").reset_index(drop=True)

    if clip_negative:
        for col in GEN_SOURCES:
            df[col] = df[col].clip(lower=0.0)

    df["Total_MW"] = df[GEN_SOURCES].sum(axis=1)
    df["Date"] = df["DateTime"].dt.strftime("%Y-%m-%d")
    df["Month"] = df["DateTime"].dt.month
    df["Month_Name"] = df["DateTime"].dt.strftime("%b")
    df["Hour"] = df["DateTime"].dt.hour
    df["Minute"] = df["DateTime"].dt.minute
    df["Slot_Hour"] = df["Hour"] + df["Minute"] / 60.0
    df["DayOfWeek"] = df["DateTime"].dt.dayofweek

    # Tag holidays if incident_reference_table.csv exists
    holiday_dates: set[str] = set()
    inc_path = root / "Clustering Results" / "incident_reference_table.csv"
    if inc_path.exists():
        inc = pd.read_csv(inc_path)
        hol = inc[inc["category"].str.contains("Holiday", case=False, na=False)]
        for _, row in hol.iterrows():
            for d in pd.date_range(row["start_date"], row["end_date"], freq="D"):
                holiday_dates.add(d.strftime("%Y-%m-%d"))

    def _day_type(row_date: str, dow: int) -> str:
        if row_date in holiday_dates:
            return "Holiday"
        if dow >= 5:
            return "Weekend"
        return "Weekday"

    df["DayType"] = [_day_type(d, w) for d, w in zip(df["Date"], df["DayOfWeek"])]
    return df


def load_auxiliary_data(project_root: Path | None = None) -> dict[str, pd.DataFrame]:
    """Load Energy Data, Reservoir Data, Peak Data, Night Peak Data, and Clustering Results if present."""
    root = project_root or find_project_root()
    out: dict[str, pd.DataFrame] = {}
    mapping = {
        "energy": root / "Cleaned Data" / "Energy Data" / "*.csv",
        "reservoir": root / "Cleaned Data" / "Reservoir Data" / "*.csv",
        "peak": root / "Cleaned Data" / "Peak Data" / "*.csv",
        "night_peak": root / "Cleaned Data" / "Night Peak Data" / "*.csv",
    }
    for key, pattern in mapping.items():
        files = sorted(glob.glob(str(pattern)))
        if files:
            out[key] = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)

    clust_dir = root / "Clustering Results"
    if (clust_dir / "outlier_events.csv").exists():
        out["outlier_events"] = pd.read_csv(clust_dir / "outlier_events.csv")
    if (clust_dir / "incident_reference_table.csv").exists():
        out["incidents"] = pd.read_csv(clust_dir / "incident_reference_table.csv")
    return out


def compute_surplus_methods(
    df: pd.DataFrame,
    must_run_floor_mw: float,
    midday_start_hour: int,
    midday_end_hour: int,
    threshold_percentile: float,
) -> pd.DataFrame:
    """Compute Method A (net-load must-run floor) and Method B (midday percentile threshold) surplus MW."""
    res = df.copy()
    # Method A: Solar exceeding system absorption room (Total_MW - must_run_floor_mw)
    absorbable = (res["Total_MW"] - must_run_floor_mw).clip(lower=0.0)
    res["Surplus_A_MW"] = (res["Solar"] - absorbable).clip(lower=0.0)

    # Method B: Midday solar exceeding p-th percentile of midday solar output
    in_midday = (res["Hour"] >= midday_start_hour) & (res["Hour"] < midday_end_hour)
    solar_thresh = float(np.percentile(res.loc[in_midday, "Solar"], threshold_percentile))
    res["Surplus_B_MW"] = np.where(in_midday, (res["Solar"] - solar_thresh).clip(lower=0.0), 0.0)
    res.attrs["method_b_threshold_mw"] = solar_thresh
    return res


def simulate_dispatch(
    surplus_mw: np.ndarray,
    thermal_mw: np.ndarray,
    hours: np.ndarray,
    power_mw: float,
    energy_mwh: float,
    rte: float,
    dod: float,
    self_discharge_per_hr: float,
    peak_start_hour: int,
    peak_end_hour: int,
    dt_hours: float = 0.25,
    init_soc_frac: float = 0.5,
) -> dict[str, Any]:
    """Chronological storage dispatch: charge from surplus solar, discharge into evening thermal peak."""
    n = len(surplus_mw)
    if energy_mwh <= 0 or power_mw <= 0:
        zeros = np.zeros(n)
        return {
            "soc_mwh": zeros,
            "charge_mw": zeros,
            "discharge_mw": zeros,
            "curtailed_mw": surplus_mw.copy(),
            "thermal_displaced_mw": zeros,
            "surplus_total_mwh": float(np.sum(surplus_mw) * dt_hours),
            "charged_mwh": 0.0,
            "discharged_mwh": 0.0,
            "curtailed_mwh": float(np.sum(surplus_mw) * dt_hours),
            "thermal_displaced_mwh": 0.0,
            "capture_pct": 0.0,
            "equiv_full_cycles": 0.0,
        }

    eta_ch = np.sqrt(rte)
    eta_dis = np.sqrt(rte)
    min_soc = (1.0 - dod) * energy_mwh
    soc = np.clip(init_soc_frac * energy_mwh, min_soc, energy_mwh)

    soc_arr = np.zeros(n)
    ch_arr = np.zeros(n)
    dis_arr = np.zeros(n)
    curt_arr = np.zeros(n)

    retention = max(0.0, 1.0 - self_discharge_per_hr * dt_hours)

    for i in range(n):
        soc *= retention
        s_mw = surplus_mw[i]
        hr = hours[i]
        in_peak = peak_start_hour <= hr < peak_end_hour

        if s_mw > 0:
            headroom_mwh = max(0.0, energy_mwh - soc)
            max_grid_ch_mw = headroom_mwh / (eta_ch * dt_hours)
            p_ch = min(s_mw, power_mw, max_grid_ch_mw)
            soc += p_ch * eta_ch * dt_hours
            ch_arr[i] = p_ch
            curt_arr[i] = s_mw - p_ch
        elif in_peak and thermal_mw[i] > 0:
            usable_mwh = max(0.0, soc - min_soc)
            max_grid_dis_mw = (usable_mwh * eta_dis) / dt_hours
            p_dis = min(power_mw, thermal_mw[i], max_grid_dis_mw)
            soc -= (p_dis / eta_dis) * dt_hours
            dis_arr[i] = p_dis

        soc_arr[i] = soc

    surplus_mwh = float(np.sum(surplus_mw) * dt_hours)
    charged_mwh = float(np.sum(ch_arr) * dt_hours)
    discharged_mwh = float(np.sum(dis_arr) * dt_hours)
    curtailed_mwh = float(np.sum(curt_arr) * dt_hours)
    capture_pct = (100.0 * charged_mwh / surplus_mwh) if surplus_mwh > 0 else 0.0
    equiv_cycles = discharged_mwh / (energy_mwh * dod) if energy_mwh * dod > 0 else 0.0

    return {
        "soc_mwh": soc_arr,
        "charge_mw": ch_arr,
        "discharge_mw": dis_arr,
        "curtailed_mw": curt_arr,
        "thermal_displaced_mw": dis_arr,
        "surplus_total_mwh": surplus_mwh,
        "charged_mwh": charged_mwh,
        "discharged_mwh": discharged_mwh,
        "curtailed_mwh": curtailed_mwh,
        "thermal_displaced_mwh": discharged_mwh,
        "capture_pct": capture_pct,
        "equiv_full_cycles": equiv_cycles,
    }


def compute_lcos(
    power_mw: float,
    energy_mwh: float,
    annual_discharged_mwh: float,
    capex_kw: float,
    capex_kwh: float,
    om_pct: float,
    lifetime_years: int,
    horizon_years: int,
    discount_rate: float,
    replacement_cost_fraction: float = 1.0,
    avoided_thermal_usd_per_mwh: float = 220.0,
) -> dict[str, float]:
    """Compute Levelized Cost of Storage (USD/MWh discharged) and simple economics over project horizon."""
    capex_0 = power_mw * 1000.0 * capex_kw + energy_mwh * 1000.0 * capex_kwh
    annual_om = capex_0 * om_pct

    pv_costs = capex_0
    pv_energy = 0.0
    for yr in range(1, horizon_years + 1):
        df_yr = 1.0 / ((1.0 + discount_rate) ** yr)
        pv_costs += annual_om * df_yr
        pv_energy += annual_discharged_mwh * df_yr
        if yr < horizon_years and (yr % int(lifetime_years) == 0):
            pv_costs += capex_0 * replacement_cost_fraction * df_yr

    lcos = pv_costs / pv_energy if pv_energy > 0 else np.inf
    annual_benefit = annual_discharged_mwh * avoided_thermal_usd_per_mwh
    net_annual_value = annual_benefit - annual_om
    simple_payback_yr = capex_0 / net_annual_value if net_annual_value > 0 else np.inf
    pv_benefits = sum(annual_benefit / ((1.0 + discount_rate) ** yr) for yr in range(1, horizon_years + 1))

    return {
        "capex_musd": capex_0 / 1e6,
        "annual_om_musd": annual_om / 1e6,
        "pv_costs_musd": pv_costs / 1e6,
        "pv_energy_gwh": pv_energy / 1e3,
        "lcos_usd_per_mwh": lcos,
        "annual_avoided_cost_musd": annual_benefit / 1e6,
        "npv_musd": (pv_benefits - pv_costs) / 1e6,
        "simple_payback_yr": simple_payback_yr,
    }


def phs_water_volume_m3(energy_mwh: float, head_m: float, turbine_eff: float = 0.88) -> float:
    """Compute upper reservoir water volume (m^3) via E = rho * g * h * V * eta."""
    rho = 1000.0  # kg/m^3
    g = 9.81      # m/s^2
    energy_joules = energy_mwh * 3.6e9
    return energy_joules / (rho * g * head_m * turbine_eff)
