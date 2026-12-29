import duckdb
from ingest import DB

SQL = """
create schema if not exists analytics;

create or replace table analytics.fct_hourly as
select
    a.city, a.ts, a.pm2_5, a.pm10,
    w.temperature_2m, w.relative_humidity_2m,
    w.wind_speed_10m, w.precipitation
from raw.air_quality a
join raw.weather w
  on a.city = w.city and a.ts = w.ts;
"""

def run():
    with duckdb.connect(DB) as con:
        con.execute(SQL)

if __name__ == "__main__":
    run()