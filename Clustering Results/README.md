# Clustering & Outlier Detection Results (Sri Lanka CEB Generation, Jan–Nov 2026)

## 1. Data Scope & Caveats
- **Dataset:** `Cleaned Data/` spanning **2026-01-27 to 2026-11-26** (281 observed days, 26,695 15-minute intervals in `Load Curve`).
- **Missingness:** 0 nulls; `Energy Data` and `Peak Data` miss `2026-03-01`, while `Load Curve` is 100% complete.
- **No Cost Columns:** No tariff or generation-cost columns exist in `Cleaned Data/`.
- **2026 Context:** Captures the **October 17, 2026 island-wide blackout** (Norochcholai Unit 1 trip & frequency collapse) and subsequent Oct 19+ coal-deficit load-shedding (Nov 2025 Cyclone Ditwah remains outside this dataset).

## 2. Methodology & Parameters (`SEED = 42`)
- **Daily Regime Clustering:** 95-slot normalised daily load curves + daily mix & reservoir features scaled with `RobustScaler`, reduced via `PCA (>=90% variance)`, clustered with **K-Means (k=4)**, **GMM (k=4)**, and **HDBSCAN (min_cluster_size=8, min_samples=3)**.
- **Contextual Outlier Detection:** Expected baseline = median by `(15-min slot × day_type × month)`. Five independent detectors: HDBSCAN noise, Isolation Forest (`contamination=0.02`), LOF (`n_neighbors=35, contamination=0.02`), `|robust_z| > 3.5`, and grid-trip/ramp rules (`ramp_pct < -7%`, `coal_diff < -60 MW`). High-confidence events require `>= 3` votes.

## 3. Key Findings
- **Daily Regimes:** 4 clear regimes emerged (Weekday Normal, Weekend/Holiday Low-Demand, Wet Monsoon/High-Hydro, and Dry/High-Thermal).
- **Outlier Events:** 92 high-confidence events were detected; 32/92 matched within ±1 day to documented 2026 holidays or May–June monsoon floods.
- **Situation Types:** Ranked generation-mix table saved in `situation_types_summary.csv` to inform pumped-hydro vs. battery dispatch modeling.

## 4. Limitations
- 10-month horizon (with 11 multi-day gaps in Aug–Nov) captures the Oct 17, 2026 blackout, but excludes late-2025 Cyclone Ditwah.
- 15-minute resolution smooths sub-second frequency/trip transients.
- Incident reference table is incomplete for minor localized feeder/plant trips.
