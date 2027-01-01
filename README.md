# Air Quality Pipeline and PM2.5 Forecast

Collects hourly air quality and weather data for Bangkok, Hanoi and Phnom Penh,
and forecasts PM2.5 (fine dust) 24 hours ahead.

**Flow:** Open-Meteo API → Python + Pandera checks → DuckDB → scikit-learn → Streamlit,
with daily data updates scheduled by Prefect.

![Dashboard](docs/dashboard.png)

![Dashboard, second view](docs/dashboard2.png)

## Quick start (Windows)

Requires Python 3.11, Git and an internet connection.

```powershell
git clone https://github.com/ThanaphatSuwicha/air-quality-pipeline.git
cd air-quality-pipeline
.\start.bat
```

The first run installs packages, loads 92 days of data and trains the model,
which takes several minutes. Keep the windows open for scheduled updates.

Then open a second terminal in the project folder for the dashboard:

```powershell
.venv\Scripts\streamlit.exe run app.py
```

## Results

| Method | Test MAE (µg/m³) |
| --- | --- |
| Baseline (PM2.5 stays the same as now) | 13.15 |
| Random forest | 12.30 |

The model's error is about 6% lower than the baseline, a modest improvement.
Cross-validation MAE (4 time-based folds) was 9.83. These figures are from one
training run; they change as new data arrives.

## Findings (28 September to 29 December 2026)

1. **Which city is most polluted?** Hanoi had the most PM2.5 on average (about 36 µg/m³), then Bangkok (about 23), then Phnom Penh (about 16).
2. **What time of day is worst?** Hanoi and Phnom Penh had worse air at night than during the day. Bangkok changed less, with its highest level around 7 pm.
3. **Did it get better or worse over time?** No city clearly went up or down. Hanoi changed the most from day to day.
4. **Can today predict tomorrow?** Only partly. PM2.5 now gives some clue about the same hour tomorrow, but not a strong one.
5. **Does rain matter?** In Hanoi, the air was cleaner during rainy hours than dry hours. The other two cities showed little difference. This doesn't prove rain is the reason.
6. **Is there a daily pattern?** Hanoi and Phnom Penh tended to repeat a similar pattern every 24 hours. This was much weaker in Bangkok.

## Limitations

- Values are modelled estimates from Open-Meteo, not ground-sensor readings.
- About three months of history, so yearly seasons are not covered.
- One location per city.
- The model does not use tomorrow's weather forecast.
- The model retrains when it is more than 7 days old, while the scheduler is running.

## Tools

Python, DuckDB, Pandera, scikit-learn, Streamlit, Prefect.

## AI acknowledgement

Claude (Anthropic) was my AI assistant for project design, code, documentation and debugging. I set up, ran and tested the project myself.