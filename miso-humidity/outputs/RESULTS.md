# Preliminary results: how close can NASA POWER weather get to MISO's daily peak load forecast?

*Generated automatically by `11_report.py` on 2026-11-30. Exploratory, four summers, 89 test days. Numbers are for the models exactly as specified in `10_models.py`; nothing was tuned on 2026.*

## 1. The short version

- **Question:** how close can a model built only on free NASA POWER weather get to MISO's own day-ahead forecast of daily peak summer load, and does adding humidity help?
- **Method:** models fitted on summers 2023, 2024 and 2025 (270 days) and tested once on summer 2026 (89 days).
- **MISO's forecast** was off by 2.18 GW (RMSE; 1.62% on average) on those days.
- **Main result, a real forecast (only the previous day's weather is used):** the regression was off by 4.80 GW with temperature only and 4.85 GW with humidity added; gradient boosting with humidity was off by 5.06 GW. MISO is off by 2.18 GW, but it has a real weather forecast for the target day and we only have yesterday's weather (see section 6.1).
- **Does humidity help in the forecast setting?** Regression, day-before weather (forecast): RMSE 4.80 GW without humidity, 4.85 GW with (+0.04 GW, +0.9%; 95% interval -0.59 to +0.48 GW): no clear difference. Gradient boosting, day-before weather (forecast): RMSE 4.90 GW without humidity, 5.06 GW with (+0.16 GW, +3.3%; 95% interval -0.29 to +0.60 GW): no clear difference.
- **Upper bound (the weather that actually happened on the target day, which no forecaster has a day ahead):** regression with humidity 2.94 GW (2.30%), gradient boosting with humidity 2.95 GW (2.22%). This shows what perfectly known weather could support. Humidity effect here: Regression, same-day weather (upper bound): RMSE 2.80 GW without humidity, 2.94 GW with (+0.14 GW, +5.1%; 95% interval -0.91 to +0.97 GW): no clear difference. Gradient boosting, same-day weather (upper bound): RMSE 2.92 GW without humidity, 2.95 GW with (+0.04 GW, +1.3%; 95% interval -0.81 to +0.92 GW): no clear difference.
- **Read this as preliminary:** four summers (three for training, one for testing), 89 test days, and changes in the load level between summers all limit what can be concluded (section 6).

## 2. What was done

- **Load:** Grid Status `miso_load` (5-minute) averaged to hourly, gaps filled from MISO's own reports after a validation (median difference 0.3%). *Daily peak* = the highest hourly average in a US Central day, June 1 to Aug 31.
- **Weather:** NASA POWER hourly data (MERRA-2 reanalysis, requested in UTC) at 8 points across the MISO footprint (Minneapolis, Madison, Detroit, St. Louis, Des Moines, Indianapolis, New Orleans, Little Rock), averaged into one MISO-wide series. Variables: temperature (daily high), specific humidity, sunlight, wind, rain.
- **Humidity variable:** specific humidity (`QV2M`) rather than dew point. Dr. Holloway advised avoiding dew point because of known problems with MERRA-2 dew point; the data also showed hours with dew point above air temperature.
- **MISO benchmark:** Grid Status `miso_load_forecast_mid_term_by_region`. MISO publishes a new forecast every day; for every hour I used the newest version (published 24-47 hours earlier), summed the 10 zones, and took each day's highest hour.
- **Models:** (1) ordinary regression: temperature and temperature squared with day-of-week and holiday adjustments, then the same plus humidity; (2) machine learning (gradient boosting, the primary one, and random forest) with four nested sets of inputs: temperature only; + humidity; + sunlight, wind and rain; + previous-day temperature and heat-wave length.
- **Two weather timings:** *day-before* uses only the previous day's weather: everything is known a day ahead, so this is the forecast setting and the main result. *Same-day* uses the weather of the day being predicted, which no forecaster has a day ahead; it is reported only as an upper bound on what perfectly known weather could support.
- **Scoring:** RMSE (typical error in GW; large misses count more), MAPE (average % error), R-squared, and bias (average prediction minus actual). Uncertainty on differences uses a block bootstrap (7-day blocks) because neighbouring days are related.
- **Two tests:** a *fixed split* (fit on 2023-2025, predict 2026) and a *walk-forward* test (each 2026 day predicted from 2023-2025 plus the 2026 days at least 2 days older), which lets models adapt to the 2026 load level.

## 3. Results on summer 2026

| Model | Weather | RMSE (GW) | MAPE (%) | R-squared | Bias (GW) | Walk-forward RMSE (GW) |
|---|---|---|---|---|---|---|
| Regression: temperature | day-before weather (forecast) | 4.80 | 3.59 | 0.754 | -1.83 | 4.75 |
| Regression: + humidity | day-before weather (forecast) | 4.85 | 3.65 | 0.749 | -2.00 | 4.77 |
| Gradient boosting: temperature | day-before weather (forecast) | 4.90 | 3.49 | 0.744 | -1.69 | 4.76 |
| Gradient boosting: + humidity | day-before weather (forecast) | 5.06 | 3.69 | 0.727 | -2.07 | 4.86 |
| Gradient boosting: + sun, wind, rain | day-before weather (forecast) | 4.89 | 3.63 | 0.745 | -2.14 | 4.80 |
| Gradient boosting: + heat-wave features | day-before weather (forecast) | 5.01 | 3.75 | 0.732 | -2.35 | 4.82 |
| Random forest: + humidity | day-before weather (forecast) | 5.50 | 4.15 | 0.677 | -1.92 | 5.37 |
| Regression: temperature | same-day weather (upper bound) | 2.80 | 2.08 | 0.916 | -1.29 | 2.73 |
| Regression: + humidity | same-day weather (upper bound) | 2.94 | 2.30 | 0.908 | -1.50 | 2.78 |
| Gradient boosting: temperature | same-day weather (upper bound) | 2.92 | 2.15 | 0.909 | -0.96 | 2.77 |
| Gradient boosting: + humidity | same-day weather (upper bound) | 2.95 | 2.22 | 0.907 | -1.22 | 2.73 |
| Gradient boosting: + sun, wind, rain | same-day weather (upper bound) | 2.84 | 2.10 | 0.914 | -1.40 | 2.68 |
| Gradient boosting: + heat-wave features | same-day weather (upper bound) | 2.79 | 2.02 | 0.917 | -1.45 | 2.42 |
| Random forest: + humidity | same-day weather (upper bound) | 3.29 | 2.35 | 0.884 | -1.24 | 3.06 |
| **MISO day-ahead forecast** | (uses a real weather forecast) | **2.18** | **1.62** | **0.949** | **+0.86** | n/a |

All 20 models are in `outputs/tables/model_comparison.csv` (in-sample numbers included). Figures: `fig_model_comparison.png`, `fig_pred_vs_actual_2026.png`, `fig_timeseries_2026.png`.

## 4. Does humidity help?

Change in RMSE when specific humidity is added (negative = humidity helps). The interval is a 95% block-bootstrap interval; if it includes zero the data cannot tell the two models apart.

| Model | Weather | Test | RMSE without (GW) | RMSE with (GW) | Change (GW) | 95% interval (GW) | Verdict |
|---|---|---|---|---|---|---|---|
| Regression | day-before weather (forecast) | fixed split | 4.80 | 4.85 | +0.04 | -0.59 to +0.48 | no clear difference |
| Random forest | day-before weather (forecast) | fixed split | 5.20 | 5.50 | +0.29 | -0.18 to +0.70 | no clear difference |
| Gradient boosting | day-before weather (forecast) | fixed split | 4.90 | 5.06 | +0.16 | -0.29 to +0.60 | no clear difference |
| Regression | day-before weather (forecast) | walk-forward | 4.75 | 4.77 | +0.02 | -0.57 to +0.50 | no clear difference |
| Random forest | day-before weather (forecast) | walk-forward | 5.10 | 5.37 | +0.27 | -0.18 to +0.69 | no clear difference |
| Gradient boosting | day-before weather (forecast) | walk-forward | 4.76 | 4.86 | +0.10 | -0.41 to +0.63 | no clear difference |
| Regression | same-day weather (upper bound) | fixed split | 2.80 | 2.94 | +0.14 | -0.91 to +0.97 | no clear difference |
| Random forest | same-day weather (upper bound) | fixed split | 3.18 | 3.29 | +0.11 | -0.77 to +1.10 | no clear difference |
| Gradient boosting | same-day weather (upper bound) | fixed split | 2.92 | 2.95 | +0.04 | -0.81 to +0.92 | no clear difference |
| Regression | same-day weather (upper bound) | walk-forward | 2.73 | 2.78 | +0.04 | -0.96 to +0.91 | no clear difference |
| Random forest | same-day weather (upper bound) | walk-forward | 2.91 | 3.06 | +0.16 | -0.84 to +1.36 | no clear difference |
| Gradient boosting | same-day weather (upper bound) | walk-forward | 2.77 | 2.73 | -0.04 | -0.91 to +0.98 | no clear difference |

Figure: `fig_humidity_effect.png`. Adding sunlight, wind and rain, then heat-wave features, to the gradient boosting model (fixed split):

- Gradient boosting, same-day weather (upper bound): RMSE 2.95 GW without sunlight, wind, rain, 2.84 GW with (-0.11 GW, -3.8%; 95% interval -0.31 to +0.06 GW): no clear difference. (adds: sunlight, wind, rain)
- Gradient boosting, same-day weather (upper bound): RMSE 2.84 GW without previous-day temperature, heat-wave length, 2.79 GW with (-0.05 GW, -1.9%; 95% interval -0.16 to +0.06 GW): no clear difference. (adds: previous-day temperature, heat-wave length)
- Gradient boosting, day-before weather (forecast): RMSE 5.06 GW without sunlight, wind, rain, 4.89 GW with (-0.17 GW, -3.4%; 95% interval -0.45 to +0.05 GW): no clear difference. (adds: sunlight, wind, rain)
- Gradient boosting, day-before weather (forecast): RMSE 4.89 GW without previous-day temperature, heat-wave length, 5.01 GW with (+0.12 GW, +2.5%; 95% interval -0.11 to +0.43 GW): no clear difference. (adds: previous-day temperature, heat-wave length)

## 5. How close to MISO?

Difference in RMSE between each model and MISO's forecast on the same days (positive = the model is further off than MISO; 95% block-bootstrap interval).

| Model | Weather | Test | Model RMSE (GW) | MISO RMSE (GW) | Difference (GW) | 95% interval (GW) | Verdict |
|---|---|---|---|---|---|---|---|
| Regression: + humidity | day-before weather (forecast) | fixed split | 4.85 | 2.18 | +2.67 | +1.67 to +3.69 | our model is worse |
| Regression: + humidity | day-before weather (forecast) | walk-forward | 4.77 | 2.18 | +2.59 | +1.56 to +3.63 | our model is worse |
| Gradient boosting: + humidity | day-before weather (forecast) | fixed split | 5.06 | 2.18 | +2.88 | +1.94 to +3.89 | our model is worse |
| Gradient boosting: + humidity | day-before weather (forecast) | walk-forward | 4.86 | 2.18 | +2.68 | +1.75 to +3.72 | our model is worse |
| Gradient boosting: + heat-wave features | day-before weather (forecast) | fixed split | 5.01 | 2.18 | +2.83 | +1.91 to +3.82 | our model is worse |
| Gradient boosting: + heat-wave features | day-before weather (forecast) | walk-forward | 4.82 | 2.18 | +2.64 | +1.73 to +3.60 | our model is worse |
| Regression: + humidity | same-day weather (upper bound) | fixed split | 2.94 | 2.18 | +0.76 | +0.03 to +1.48 | our model is worse |
| Regression: + humidity | same-day weather (upper bound) | walk-forward | 2.78 | 2.18 | +0.59 | -0.12 to +1.30 | no clear difference |
| Gradient boosting: + humidity | same-day weather (upper bound) | fixed split | 2.95 | 2.18 | +0.77 | +0.10 to +1.54 | our model is worse |
| Gradient boosting: + humidity | same-day weather (upper bound) | walk-forward | 2.73 | 2.18 | +0.55 | -0.07 to +1.28 | no clear difference |
| Gradient boosting: + heat-wave features | same-day weather (upper bound) | fixed split | 2.79 | 2.18 | +0.61 | -0.09 to +1.33 | no clear difference |
| Gradient boosting: + heat-wave features | same-day weather (upper bound) | walk-forward | 2.42 | 2.18 | +0.24 | -0.42 to +0.89 | no clear difference |

## 6. Caveats (please read before quoting any number)

1. **Observed vs. forecast weather.** NASA POWER describes weather that already happened; it has no forecasts. The *day-before* models therefore use yesterday's weather as a stand-in for tomorrow's, while MISO's forecast used an actual weather forecast for the target day. This handicaps our models and probably explains much of the gap to MISO. The *same-day* models are told the true weather, which MISO did not have, so they flatter the models. What NASA POWER data alone can support lies between the two; only the day-before numbers are a real forecast.
2. **Level shift between summers.** Daily peaks were about 2.5% higher in 2026 than in 2025, and 2026 was also warmer. A model trained only on earlier summers carries their load level into 2026: the bias column shows the average over- or under-prediction (MISO: +0.86 GW). The walk-forward test shows how much of this goes away when models may learn from earlier 2026 days. This is a description, not an explanation of the shift.
3. **Hotter days than the training summers.** Tree-based models cannot predict beyond the range they saw in training; if 2026 has hotter days than 2023-2025, gradient boosting and random forest will under-predict them while the regression can extrapolate.
4. **Small sample.** Three training summers (about 270 days) and one test summer (89 days). Differences of a few tenths of a GW between models are within noise; use the intervals.
5. **MISO's forecast product.** The Grid Status dataset is MISO's mid-term load forecast; I used the newest version of each hour (published 24-47 hours ahead). That may be older than MISO's true day-ahead forecast, which would make MISO look slightly worse than it is. Publish times in the data look like date stamps, not exact release times.
6. **Weather source.** MERRA-2 reanalysis (0.5 x 0.625 degree grid), 8 points averaged equally. Population or load weighting, and more points, may help. Dew point from MERRA-2 was not used (see section 2).
7. **Days excluded from every model:** the first 2 days of each summer (no lagged weather), any day with a missing load hour, and 2026-08-31 (NASA solar data missing for its last 5 hours). Every model and MISO are scored on exactly the same days.
8. **Filled load hours** come from MISO's own reports (a slightly different source than the 5-minute Grid Status data); validation was within 0.3% (median).

## 7. Decisions needed from Dr. Holloway

1. **Framing:** is it acceptable to headline the day-before (forecast) results and show same-day only as an upper bound, with the caveat in 6.1?
2. **Level shift:** keep the fixed split plus walk-forward, or add a year adjustment (for example modelling the logarithm of load)?
3. **What counts as meaningfully better:** I used a 95% block-bootstrap interval that excludes zero. Is that the right bar?
4. **Next variables and weighting:** population-weighted weather, more MISO points, Heat Index, hour-of-peak analysis, and additional summers (the second pass).
5. **Secondary question (2025 to 2026 jump):** not yet analysed; the data so far show 2026 was about 1.2 C warmer.

## 8. Files

- Tables (`outputs/tables/`): `model_comparison.csv`, `humidity_effect.csv`, `vs_miso.csv`, `best_params.csv`, `predictions_daily.csv`, `walk_forward_predictions.csv`, `feature_notes.csv`.
- Figures (`outputs/figures/`): `fig_model_comparison.png`, `fig_humidity_effect.png`, `fig_pred_vs_actual_2026.png`, `fig_timeseries_2026.png`, plus `peak_vs_tmax.png` from the merge step.
- Scripts (`code/`): `06_merge.py`, `08_forecast_daily.py`, `09_build_features.py`, `10_models.py`, `11_report.py`. LOG.md records every decision.
