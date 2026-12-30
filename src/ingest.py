import sys
import duckdb
import pandas as pd
import pandera.pandas as pa
import requests
from pathlib import Path
DB = str(Path(__file__).resolve().parent.parent / "air.duckdb")

CITIES = {
    "Bangkok": (13.75, 100.50),
    "Hanoi": (21.03, 105.85),
    "Phnom Penh": (11.56, 104.92),
}

SOURCES = {
    "air_quality": ("https://air-quality-api.open-meteo.com/v1/air-quality",
                    ["pm2_5", "pm10"]),
    "weather": ("https://api.open-meteo.com/v1/forecast",
                ["temperature_2m", "relative_humidity_2m",
                 "wind_speed_10m", "precipitation"]),
}

# Data quality rules, checked before air quality rows are saved
air_schema = pa.DataFrameSchema(
    {
        "ts": pa.Column("datetime64[ns]", coerce=True),
        "pm2_5": pa.Column(float, pa.Check.ge(0), coerce=True),
        "pm10": pa.Column(float, pa.Check.ge(0), coerce=True),
    },
    unique=["ts"],
)

weather_schema = pa.DataFrameSchema({
    "temperature_2m": pa.Column(float, pa.Check.in_range(-10, 55), coerce=True),
    "relative_humidity_2m": pa.Column(float, pa.Check.in_range(0, 100), coerce=True),
    "wind_speed_10m": pa.Column(float, pa.Check.ge(0), coerce=True),
    "precipitation": pa.Column(float, pa.Check.ge(0), coerce=True),
})

def fetch(url, cols, lat, lon, days):
    params = {"latitude": lat, "longitude": lon, "hourly": ",".join(cols),
              "past_days": days, "forecast_days": 1, "timezone": "UTC"}
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    df = pd.DataFrame(r.json()["hourly"]).rename(columns={"time": "ts"})
    df["ts"] = pd.to_datetime(df["ts"])
    now = pd.Timestamp.now(tz="UTC").tz_localize(None)
    return df[df["ts"] <= now].dropna()

def upsert(con, df, table, cols):
    fields = ", ".join(f"{c} double" for c in cols)
    con.execute(f"create table if not exists raw.{table} "
                f"(city text, ts timestamp, {fields}, primary key (city, ts))")
    updates = ", ".join(f"{c} = excluded.{c}" for c in cols)
    # DuckDB can read the pandas DataFrame `df` directly by its name
    con.execute(f"insert into raw.{table} by name select * from df "
                f"on conflict (city, ts) do update set {updates}")

def run(days=3):
    with duckdb.connect(DB) as con:  # closes the file when done
        con.execute("create schema if not exists raw")
        for city, (lat, lon) in CITIES.items():
            for table, (url, cols) in SOURCES.items():
                df = fetch(url, cols, lat, lon, days)
                schema = air_schema if table == "air_quality" else weather_schema
                df = schema.validate(df)
                df["city"] = city
                upsert(con, df, table, cols)
                print(city, table, len(df))

def load_hourly():
    with duckdb.connect(DB, read_only=True) as con:
        return con.execute("select * from analytics.fct_hourly").df()

if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 3)