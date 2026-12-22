"""Forecaster: opens the app kept in a private repo."""

import runpy

import streamlit as st

import launch


@st.cache_resource(ttl="30m", show_spinner="Opening the Forecaster…")
def version():
    return launch.newest(st.secrets["FORECASTER_KEY"])


try:
    folder = version()
except Exception as problem:  # noqa: BLE001 - say so plainly, without the key or the address
    print(type(problem).__name__)
    st.set_page_config("Forecaster", layout="wide")
    st.warning("The Forecaster could not be opened right now. Please reload the page in a few minutes.")
    st.stop()
if launch.use(folder):
    st.cache_data.clear()                                      # the old version's days and forecasts
    st.cache_resource.clear()
runpy.run_path(str(folder / "streamlit_app.py"), run_name="__main__")
