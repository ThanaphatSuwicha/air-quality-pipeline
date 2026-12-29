import sys
import altair as alt
import joblib
import pandas as pd
import streamlit as st

sys.path.append("src")
from features import FEATURES, make_features
from ingest import load_hourly

st.set_page_config(page_title="Air Quality Forecast", page_icon="🌤️", layout="wide")

@st.cache_data(ttl=600)  # reread the database at most every 10 minutes
def get_data():
    return load_hourly()

@st.cache_resource(ttl=600)
def get_model():
    return joblib.load("model.joblib")

df = get_data()

with st.sidebar:
    st.header("Settings")
    city = st.selectbox("City", sorted(df["city"].unique()))
    days = st.radio("Chart period (days)", [3, 7, 30], index=1, horizontal=True)
    st.caption("Source: Open-Meteo. Modelled estimates, not sensor readings.")

data = make_features(df[df["city"] == city])
latest = data.dropna(subset=FEATURES).tail(1)
now = latest["pm2_5"].iloc[0]
pred = get_model().predict(latest[FEATURES])[0]
mean24 = latest["pm_mean24"].iloc[0]
local = latest["ts"].iloc[0] + pd.Timedelta(hours=7)

st.title(f"Air quality in {city}")
st.caption(f"Data as of {local:%d %b %Y, %H:%M} (UTC+7)")

col1, col2, col3 = st.columns(3)
col1.metric("PM2.5 now (µg/m³)", f"{now:.1f}", border=True)
col2.metric("Forecast 24 h later", f"{pred:.1f}", f"{pred - now:+.1f}",
            delta_color="inverse", border=True)
col3.metric("Average, last 24 h", f"{mean24:.1f}", border=True)

if mean24 > 15:
    st.warning("The 24-hour average is above the WHO guideline of 15 µg/m³.")
else:
    st.success("The 24-hour average is within the WHO guideline of 15 µg/m³.")

st.subheader(f"Last {days} days and next 24 hours")
chart = data.assign(time=data["ts"] + pd.Timedelta(hours=7)).tail(days * 24)

# Each of the last 24 hours gives a forecast for the same hour a day later
recent = data.tail(24).dropna(subset=FEATURES)
future = pd.DataFrame({
    "time": recent["ts"] + pd.Timedelta(hours=31),  # +24 h ahead, +7 h local
    "pm2_5": get_model().predict(recent[FEATURES]),
    "type": "Forecast",
})

actual = chart[["time", "pm2_5"]].assign(type="Actual")
start = actual.dropna().tail(1).assign(type="Forecast")  # joins the two lines
lines = pd.concat([actual, start, future])

x = alt.X("time:T", title="Local time",
          axis=alt.Axis(format="%a %d %b", tickCount="day", grid=True))
y = alt.Y("pm2_5:Q", title="PM2.5 (µg/m³)")

# Select the time closest to the mouse, at any height
nearest = alt.selection_point(fields=["time"], nearest=True,
                              on="pointerover", empty=False)

line = alt.Chart(lines).mark_line().encode(
    x=x, y=y,
    color=alt.Color("type:N", title=None, legend=alt.Legend(orient="top")),
    strokeDash=alt.StrokeDash(
        "type:N", title=None,
        scale=alt.Scale(domain=["Actual", "Forecast"], range=[[1, 0], [6, 4]])),
)

points = pd.concat([actual, future]).dropna()  # one row per time
base = alt.Chart(points)

rule = base.mark_rule(color="gray").encode(
    x=x,
    opacity=alt.condition(nearest, alt.value(0.7), alt.value(0)),
    tooltip=[
        alt.Tooltip("time:T", title="Time", format="%a %d %b %Y, %H:%M"),
        alt.Tooltip("pm2_5:Q", title="PM2.5", format=".1f"),
        alt.Tooltip("type:N", title="Type"),
    ],
).add_params(nearest)

dot = base.mark_circle(size=80).encode(x=x, y=y).transform_filter(nearest)

st.altair_chart(line + rule + dot, width="stretch")

with st.expander("See recent data"):
    st.dataframe(chart[["time", "pm2_5", "temperature_2m", "wind_speed_10m",
                        "precipitation"]].tail(24).iloc[::-1],
                 hide_index=True)
                 