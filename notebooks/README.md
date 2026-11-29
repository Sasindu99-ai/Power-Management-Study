# Sri Lanka Power Management Study — Storage Sizing, Solar Scenarios & Resilience

This folder contains three reproducible, first-cut screening notebooks evaluating whether excess solar energy in Sri Lanka can be stored economically and effectively using **Pumped-Hydro Storage (PHS)** versus **Utility-Scale Battery Energy Storage (BESS)**, along with shared utilities and centralized model assumptions.

> **Disclaimer:** This is a **first-cut screening model**, not a bankable feasibility study. All economic and operational parameters marked `placeholder-to-confirm-with-CEB` must be validated with the Ceylon Electricity Board (CEB) and Public Utilities Commission of Sri Lanka (PUCSL).

---

## 1. Files in `notebooks/`

- [`assumptions.yaml`](file:///d:/UOP/Projects/PMS/Power-Management-Study/notebooks/assumptions.yaml) — Single source of truth for all 50 model parameters (value, unit, low/high range, source, confidence).
- [`utils.py`](file:///d:/UOP/Projects/PMS/Power-Management-Study/notebooks/utils.py) — Dependency-free YAML loader, data loaders, surplus calculators, chronological dispatch simulator, LCOS calculator, PHS water-volume check, and plotting helpers.
- [`01_storage_sizing.ipynb`](file:///d:/UOP/Projects/PMS/Power-Management-Study/notebooks/01_storage_sizing.ipynb) — Data inspection (Step 0), Method A vs. B surplus solar & duck curves, chronological sizing sweep, PHS vs. BESS LCOS & physical reservoir check, tornado & duration break-even sensitivity.
- [`02_solar_scenarios.ipynb`](file:///d:/UOP/Projects/PMS/Power-Management-Study/notebooks/02_solar_scenarios.ipynb) — Baseline (21.16% solar) vs. 10%, 20%, and 30% solar share scenarios (+5-year demand growth variant) across No Storage, BESS, and PHS.
- [`03_resilience_analysis.ipynb`](file:///d:/UOP/Projects/PMS/Power-Management-Study/notebooks/03_resilience_analysis.ipynb) — Analysis of 2026 grid disturbances, monsoon floods, solar/cloud ramps, and holiday regimes (`-3d` to `+3d`), plus honest storage counterfactuals.
- `figures/` — All generated charts (PNG, 150 DPI, titled with units and one-line takeaways).

---

## 2. How to Run

From the repository root using the project `.venv`:

```powershell
.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace notebooks\01_storage_sizing.ipynb
.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace notebooks\02_solar_scenarios.ipynb
.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace notebooks\03_resilience_analysis.ipynb
```

Or open in Jupyter / VS Code and click **Restart & Run All** (`SEED = 42`).

---

## 3. Data Used & Known Limitations

- **Source:** `Cleaned Data/` (CEB generation telemetry from `edlcare.edl.lk/gensum/details`), spanning **2026-01-27 to 2026-11-26** (281 observed days across 304 calendar days, 26,695 15-minute intervals in `Load Curve/`, 0 nulls).
- **Missingness:** `Load Curve` has 95 slots/day (`00:15`–`23:45`), creating a 30-min step across midnight, plus 11 multi-day gaps in Aug–Nov (`Energy Data`, `Night Peak`, `Peak`, and `Reservoir Data` have 277–280 observed days).
- **No Cost Columns:** `Cleaned Data/` contains zero tariff or fuel-cost columns; generation costs come from PUCSL/CEB literature and placeholders in `assumptions.yaml`.
- **Rooftop Solar Limitation:** `Cleaned Data/` tracks grid-connected utility/IPP solar; behind-the-meter rooftop solar is largely invisible in net demand.
- **Outlier Events:** `Clustering Results/outlier_events.csv` and `incident_reference_table.csv` (20 verified incidents, including the Oct 17, 2026 island-wide blackout) are used in Notebook 03.

---

## 4. Assumptions to Confirm with CEB (One-Page Priority List)

Ordered by how strongly each parameter swings LCOS, surplus volume, and PHS vs. BESS break-even (from Notebook 01 sensitivity analysis):

| Priority | Parameter (`assumptions.yaml`) | Current Value [Range] | Confidence | Why It Matters Most |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Surplus / Must-Run Floor** (`surplus_definition.must_run_floor_mw`) & **Utilization** (cycles/yr) | `850 MW` [600–1,100 MW] | `placeholder-to-confirm-with-CEB` | **#1 LCOS driver.** Determines how much midday solar is truly surplus vs. absorbed by Lakvijaya Coal/hydro, and whether storage cycles enough to amortize CapEx. |
| **2** | **PHS Site CapEx** (`phs.capex_power_usd_per_kw`, `capex_energy_usd_per_kwh`) | `$1,100/kW` + `$75/kWh` | `literature` (NREL / Maha Oya) | **#2 LCOS driver.** Site-specific tunneling, land, and reservoir excavation costs at Maha Oya (600 MW / 520 m head) determine whether PHS beats BESS at 4–6h. |
| **3** | **Utility Discount Rate / WACC** (`general.discount_rate`) | `8%/yr` [5%–12%] | `placeholder-to-confirm-with-CEB` | **#3 LCOS driver.** High discount rates (≥10–12%) penalize capital-intensive, 50-year PHS and favor lower-upfront BESS. |
| **4** | **Avoided Thermal Marginal Cost** (`generation_costs_usd_per_mwh.Thermal-Oil`) | `$220/MWh` [155–270] | `literature` (PUCSL) | Determines project NPV and payback; depends on whether displaced peaking units are heavy fuel oil, diesel, or IPP capacity-contracted plants. |
| **5** | **BESS CapEx & Replacement Cost** (`bess.capex_energy_usd_per_kwh`, `replacement_cost_fraction`) | `$260/kWh`, `65%` at yr 15 | `literature` (NREL ATB 2024) | Rapid LFP price declines or lower augmentation costs shift the PHS vs. BESS break-even duration beyond 4–6 hours. |
| **6** | **Midday Threshold / Curtailment Logs** (`surplus_definition.threshold_solar_percentile`) | `P75` (1,677 MW) | `placeholder-to-confirm-with-CEB` | Needed to validate Method B against actual CEB solar curtailment logs and rooftop solar backfeed. |
| **7** | **Demand Growth & Evening Peak Window** (`scenarios.demand_growth_rate_per_year`, `18:00–22:00`) | `4%/yr` [2%–6%] | `placeholder-to-confirm-with-CEB` | Higher demand growth increases midday solar absorption headroom and alters when 30% solar triggers heavy curtailment. |
| **8** | **LKR/USD Exchange Rate** (`general.lkr_per_usd`) | `300 LKR/USD` [285–325] | `placeholder-to-confirm-with-CEB` | Converts local LKR/kWh PUCSL tariffs into USD/MWh for comparison with imported BESS/PHS equipment. |
| **9** | **Contingency Initial SoC & Grid-Forming Rules** (`resilience.initial_soc_fraction`) | `75%` [50%–100%] | `placeholder-to-confirm-with-CEB` | Governs how many hours of N-1 plant-trip reserve storage can guarantee without compromising daily solar arbitrage. |

---

## 5. Full Assumption Inventory by Confidence Level

- **`data-derived` (7):** `random_seed` (42), `dt_hours` (0.25 h), `annualization_factor` (2.0166), `midday_window_start_hour` (10), `midday_window_end_hour` (15), `evening_peak_start_hour` (18), `evening_peak_end_hour` (22), `solar_target_shares` ([10%, 20%, 30%]), `event_window_days` (3), `robust_z_threshold` (3.5).
- **`literature` (32):** All PHS & BESS techno-economic parameters ([NREL ATB 2024](https://atb.nrel.gov/), IEC, IEEE 2800), Maha Oya head height (`520 m`), PUCSL generation costs (`Thermal-Oil`, `Coal`, `Major Hydro`, `SPP Minihydro`, `Solar`), and IPCC emission factors.
- **`placeholder-to-confirm-with-CEB` (11):** `lkr_per_usd`, `discount_rate`, `must_run_floor_mw`, `threshold_solar_percentile`, `phs.self_discharge_per_hour`, `Wind` & `SPP Biomass` costs, `demand_growth_rate_per_year`, `initial_soc_fraction`.
