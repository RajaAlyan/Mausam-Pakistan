"""The notebook and Streamlit import the SAME input and decision rules."""

import numpy as np
import pandas as pd

CITIES = sorted(
    [
        "Islamabad",
        "Rawalpindi",
        "Lahore",
        "Karachi",
        "Peshawar",
        "Multan",
        "Hyderabad",
        "Faisalabad",
        "Sialkot",
        "Quetta",
    ]
)
FIELDS = [
    "HighC",
    "LowC",
    "HumidityPct",
    "PressureChangeHPa",
    "RainLateMM",
    "Cloud23Pct",
    "CloudPct",
    "WindKmh",
    "RainMM",
]
WET = ["Rain", "Thunderstorm"]
DRY = ["Sunny", "Cloudy", "Windy"]


def features(data):
    # Only information available by the end of the input day.
    x = data[FIELDS].astype(float).copy()
    angle = 2 * np.pi * pd.to_datetime(data.Date).dt.dayofyear / 365.25
    x["Season_sin"] = np.sin(angle)
    x["Season_cos"] = np.cos(angle)
    x["Temperature_range"] = x.HighC - x.LowC
    for city in CITIES:
        x[city] = (data.City == city).astype(int)
    return x


def probabilities(model, data):
    values = model.predict_proba(features(data))
    return pd.DataFrame(values, columns=model.classes_)


def decide(scores, threshold):
    # Combine the two wet types before choosing the most likely subtype.
    rain_score = scores[WET].sum(axis=1)
    is_wet = rain_score >= threshold
    sky = np.where(is_wet, scores[WET].idxmax(axis=1), scores[DRY].idxmax(axis=1))
    return pd.DataFrame(
        {
            "RainScore": rain_score,
            "RainTomorrow": np.where(is_wet, "Yes", "No"),
            "WeatherTomorrow": sky,
        }
    )


# Importing this file in the notebook does not launch the dashboard.
if __name__ == "__main__":
    import datetime, math, joblib
    from pathlib import Path
    import streamlit as st
    import streamlit.components.v1 as components

    st.set_page_config(page_title="Mausam • Rain Tomorrow", page_icon="🌦️", layout="wide")
    st.markdown(
        """<style>
    .stApp{background:#f3f6fb} header, footer, #MainMenu {display:none!important}
    .stMainBlockContainer {padding:0!important; max-width:none!important}
    [data-testid=stVerticalBlock] {gap:0!important}
    iframe {display:block;border:none}
    [data-testid=stElementContainer]:has(iframe){opacity:1!important}
    </style>""",
        unsafe_allow_html=True,
    )
    root = Path(__file__).resolve().parent
    path = root / "weather.joblib"
    dashboard = components.declare_component("mausam", path=str(root / "ui"))


    @st.cache_resource(show_spinner=False)
    def load_model(version):
        return joblib.load(path)


    if not path.exists():
        st.error("The saved model is missing. Run all cells in Train_Weather.ipynb first.")
        st.stop()

    bundle = load_model(path.stat().st_mtime_ns)
    model = bundle["model"]
    stats = bundle["stats"]
    examples = bundle["examples"]


    def forecast(values):
        row = pd.DataFrame([values])
        scores = probabilities(model, row)
        result = decide(scores, stats["cutoff"]).iloc[0].to_dict()
        result["scores"] = scores.iloc[0].to_dict()
        result["input"] = values
        return result


    if "answer" not in st.session_state or st.session_state.get("version") != path.stat().st_mtime_ns:
        st.session_state.version = path.stat().st_mtime_ns
        st.session_state.answer = forecast(examples["Thunderstorm"])
        st.session_state.event = ""
        st.session_state.message = ""

    event = dashboard(
        key="sky",
        cities=CITIES,
        report=stats,
        examples=examples,
        prediction=st.session_state.answer,
        token=st.session_state.event,
        error=st.session_state.message,
        default=None,
    )
    if event and event.get("id") != st.session_state.event:
        st.session_state.event = event["id"]
        try:
            raw = event["input"]
            values = {f: float(raw[f]) for f in FIELDS}
            if raw["City"] not in CITIES or not all(map(math.isfinite, values.values())):
                raise ValueError
            if values["HighC"] < values["LowC"]:
                raise ValueError
            values["Date"] = datetime.date.fromisoformat(raw["Date"]).isoformat()
            values["City"] = raw["City"]
            st.session_state.answer = forecast(values)
            st.session_state.message = ""
        except (ValueError, TypeError, KeyError):
            st.session_state.message = "Check the city, date and weather measurements."
        st.rerun()
