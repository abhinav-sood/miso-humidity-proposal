"""
14_humidity_by_summer.py

DIAGNOSTIC (not a new model). Question: does humidity carry information about peak load WITHIN each summer,
and does that information carry over from one summer to another?

Reads:   data/processed/model_table_same_day.csv, model_table_day_before.csv   (from 09_build_features.py)
Writes:  outputs/tables/humidity_by_summer.csv

It uses the same simple regressions as 10_models.py:
    R1  peak ~ tmax + tmax^2 + day of week + holiday
    R2  R1 + specific humidity + tmax x humidity
In R2 the "humidity coefficient" is the change in the daily peak (MW) for one more g/kg of specific humidity
on a day of average temperature (temperature and humidity are centred, so this is well defined).

Three parts
  A  Within one summer: do R1 and R2 differ when predicting held-out blocks of days of the SAME summer?
     (5 contiguous blocks of days; fit on 4 blocks, predict the 5th.)
  B  The humidity coefficient of R2 fitted separately on each summer, with a 95% moving-block bootstrap interval
     (7-day blocks, 1,000 resamples). If the coefficient is similar in every summer the effect is stable;
     if it changes a lot or flips sign, it is not.
  C  Across summers (leave-one-summer-out, training summers 2023-2025 ONLY): fit R1 and R2 on two summers,
     predict the third. This is the "does it carry over to a new summer" test.

Rules (see LOG.md): this is descriptive. 2026 is the test summer. 2026 appears in A and B only as a labelled,
descriptive row; it is never used in C and nothing (feature, setting, model) is chosen from it.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = PROJECT_ROOT / "data" / "processed"
TABLE_DIR = PROJECT_ROOT / "outputs" / "tables"
TABLE_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_YEARS = [2023, 2024, 2025]
TEST_YEAR = 2026
CAL = [f"dow_{d}" for d in range(1, 7)] + ["holiday"]
N_BOOT, BLOCK, N_FOLDS = 1000, 7, 5
rng = np.random.default_rng(42)


def design(df, cen, kind):
    tc = (df["tmax"] - cen["tmax"]).to_numpy()
    cols = [np.ones(len(df)), tc, tc ** 2]
    if kind == "R2":
        qc = (df["qv_mean"] - cen["qv_mean"]).to_numpy()
        cols += [qc, tc * qc]
    cols += [df[c].to_numpy(dtype=float) for c in CAL]
    return np.column_stack(cols)


def fit(df, kind):
    cen = {"tmax": df["tmax"].mean(), "qv_mean": df["qv_mean"].mean()}
    beta, *_ = np.linalg.lstsq(design(df, cen, kind), df["peak_mw"].to_numpy(), rcond=None)
    return beta, cen


def predict(beta, cen, df, kind):
    return design(df, cen, kind) @ beta


def rmse(e):
    return float(np.sqrt(np.mean(np.asarray(e) ** 2)))


rows = []
for timing in ["day_before", "same_day"]:
    path = PROC_DIR / f"model_table_{timing}.csv"
    if not path.exists():
        sys.exit(f"Missing {path}. Run 09_build_features.py first.")
    tab = pd.read_csv(path, index_col="local_day", parse_dates=["local_day"]).sort_index()

    # ---------------- A and B: one summer at a time (training summers, then 2026 as a descriptive row)
    for year in TRAIN_YEARS + [TEST_YEAR]:
        d = tab[tab["year"] == year]
        n = len(d)
        # A: contiguous blocks inside the summer
        parts = np.array_split(np.arange(n), N_FOLDS)
        e1, e2 = np.zeros(n), np.zeros(n)
        for part in parts:
            tr, te = d.iloc[np.setdiff1d(np.arange(n), part)], d.iloc[part]
            for kind, store in (("R1", e1), ("R2", e2)):
                b, c = fit(tr, kind)
                store[part] = predict(b, c, te, kind) - te["peak_mw"].to_numpy()
        # B: humidity coefficient of R2 on this summer, with a block bootstrap
        b_full, cen = fit(d, "R2")
        coef = float(b_full[3])                                   # index 3 = centred humidity
        n_blocks = int(np.ceil(n / BLOCK))
        boots = np.empty(N_BOOT)
        for k in range(N_BOOT):
            starts = rng.integers(0, n - BLOCK + 1, n_blocks)
            idx = np.concatenate([np.arange(s, s + BLOCK) for s in starts])[:n]
            bb, _ = fit(d.iloc[idx], "R2")
            boots[k] = bb[3]
        rows.append({
            "part": "A+B within one summer", "timing": timing, "summer": year,
            "role": "training summer" if year in TRAIN_YEARS else "TEST summer (descriptive only)",
            "n_days": n, "rmse_R1_gw": rmse(e1) / 1000, "rmse_R2_gw": rmse(e2) / 1000,
            "change_gw": (rmse(e2) - rmse(e1)) / 1000,
            "humidity_coef_mw_per_gkg": coef,
            "coef_ci_low": float(np.percentile(boots, 2.5)), "coef_ci_high": float(np.percentile(boots, 97.5)),
        })

    # ---------------- C: leave-one-summer-out across the training summers only
    for held in TRAIN_YEARS:
        tr = tab[tab["year"].isin([y for y in TRAIN_YEARS if y != held])]
        te = tab[tab["year"] == held]
        assert held not in set(tr["year"]) and TEST_YEAR not in set(tr["year"])
        res = {}
        for kind in ("R1", "R2"):
            b, c = fit(tr, kind)
            res[kind] = predict(b, c, te, kind) - te["peak_mw"].to_numpy()
        rows.append({
            "part": "C across summers", "timing": timing, "summer": held,
            "role": f"held out; trained on {[y for y in TRAIN_YEARS if y != held]}",
            "n_days": len(te), "rmse_R1_gw": rmse(res["R1"]) / 1000, "rmse_R2_gw": rmse(res["R2"]) / 1000,
            "change_gw": (rmse(res["R2"]) - rmse(res["R1"])) / 1000,
            "humidity_coef_mw_per_gkg": np.nan, "coef_ci_low": np.nan, "coef_ci_high": np.nan,
        })

out = pd.DataFrame(rows)
out.to_csv(TABLE_DIR / "humidity_by_summer.csv", index=False)

# ------------------------------------------------------------------------------------------
# Print a readable summary
# ------------------------------------------------------------------------------------------
pd.set_option("display.width", 200)
for timing in ["day_before", "same_day"]:
    sub = out[out["timing"] == timing]
    print(f"\n================ weather timing: {timing} ================")
    ab = sub[sub["part"] == "A+B within one summer"]
    print("\nA+B. One summer at a time. 'change' = RMSE with humidity minus RMSE without, on held-out blocks of the\n"
          "same summer (negative = humidity helps). Coefficient = MW per extra g/kg of humidity, with 95% interval.")
    for r in ab.itertuples():
        print(f"  {r.summer}  {r.role:<32} change {r.change_gw:+5.2f} GW   "
              f"coefficient {r.humidity_coef_mw_per_gkg:+7.0f}  [{r.coef_ci_low:+7.0f}, {r.coef_ci_high:+7.0f}]")
    c = sub[sub["part"] == "C across summers"]
    print("\nC. New summer (trained on the other two training summers). 'change' as above.")
    for r in c.itertuples():
        print(f"  held out {r.summer}: RMSE without {r.rmse_R1_gw:5.2f} GW, with {r.rmse_R2_gw:5.2f} GW, change {r.change_gw:+5.2f} GW")

print("\nHow to read it:")
print("  * Humidity helps WITHIN a summer (A negative, B interval away from 0) but not ACROSS summers (C near zero or positive)")
print("    -> the effect exists but is not stable from one summer to the next.")
print("  * A near zero everywhere and B intervals that include 0 -> no detectable humidity effect at all.")
print("  * B coefficients similar in size and sign every summer, and C negative -> humidity helps and is stable.")
print("  The 2026 row is descriptive only; nothing was chosen from it.")
print("\nSaved outputs/tables/humidity_by_summer.csv")