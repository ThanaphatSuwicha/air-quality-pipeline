import pandas as pd

CITY_NAMES = ["Bangkok", "Hanoi", "Phnom Penh"]  # match CITIES in ingest.py

FEATURES = ["pm2_5", "pm_lag24", "pm_mean24", "hour", "temperature_2m",
            "relative_humidity_2m", "wind_speed_10m", "precipitation"
            ] + [f"city_{name}" for name in CITY_NAMES]

def make_features(df):
    out = []
    for city, g in df.groupby("city"):
        g = g.set_index("ts").sort_index().asfreq("h")
        g["city"] = city
        for name in CITY_NAMES:
            g[f"city_{name}"] = int(city == name)
        g["pm_lag24"] = g["pm2_5"].shift(24)
        g["pm_mean24"] = g["pm2_5"].rolling(24, min_periods=18).mean()
        g["hour"] = g.index.hour
        g["target"] = g["pm2_5"].shift(-24)
        out.append(g.reset_index())
    return pd.concat(out, ignore_index=True)