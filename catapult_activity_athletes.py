"""
Catapult Activity → Athletes Viewer
-----------------------------------
A small Streamlit app that lets you pick an activity from your Catapult
OpenField (Connect API) account and see which athletes participated, with
their athlete IDs and names alongside the activity ID and name.

Run with:
    streamlit run catapult_activity_athletes.py

You'll need a Catapult Connect API token (Bearer token). Generate one in
OpenField Cloud under the "API Token Admin" module.
"""

import requests
import pandas as pd
import streamlit as st
from datetime import datetime

# ---------------------------------------------------------------------------
# Catapult Connect API base URLs by region
# ---------------------------------------------------------------------------
REGION_BASE_URLS = {
    "Asia-Pacific (AU)": "https://connect-au.catapultsports.com/api/v6",
    "North America (US)": "https://connect-us.catapultsports.com/api/v6",
    "EMEA (Europe)":     "https://connect-eu.catapultsports.com/api/v6",
}

# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------
def _headers(token: str) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "accept": "application/json",
    }


@st.cache_data(ttl=300, show_spinner=False)
def fetch_activities(base_url: str, token: str) -> list[dict]:
    """Get the list of activities for the account."""
    r = requests.get(f"{base_url}/activities", headers=_headers(token), timeout=30)
    r.raise_for_status()
    return r.json()


@st.cache_data(ttl=300, show_spinner=False)
def fetch_athletes_in_activity(base_url: str, token: str, activity_id: str) -> list[dict]:
    """Get the athletes that participated in a given activity."""
    r = requests.get(
        f"{base_url}/activities/{activity_id}/athletes",
        headers=_headers(token),
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def fmt_activity_time(ts) -> str:
    """Convert a unix timestamp (or string) to a readable date, or '' on failure."""
    if ts in (None, "", 0, "0"):
        return ""
    try:
        return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M")
    except (ValueError, TypeError, OSError):
        return str(ts)


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Catapult Activity → Athletes", page_icon="🏉", layout="wide")
st.title("🏉 Catapult Activity → Athletes")
st.caption("Pick an activity and see which athletes are in it.")

# --- Sidebar: credentials & region -----------------------------------------
with st.sidebar:
    st.header("Connection")
    region = st.selectbox("Region", list(REGION_BASE_URLS.keys()), index=0)
    base_url = REGION_BASE_URLS[region]

    token = st.text_input(
        "API Token",
        type="password",
        help="Bearer token from OpenField Cloud → API Token Admin",
    )

    st.markdown(
        f"**Base URL:** `{base_url}`\n\n"
        "Token is kept only in this session and never stored on disk."
    )

    if st.button("🔄 Clear cache"):
        st.cache_data.clear()
        st.success("Cache cleared.")

# --- Main: gate on token ---------------------------------------------------
if not token:
    st.info("👈 Enter your Catapult API token in the sidebar to get started.")
    st.stop()

# --- Load activities -------------------------------------------------------
try:
    with st.spinner("Loading activities..."):
        activities = fetch_activities(base_url, token)
except requests.HTTPError as e:
    st.error(f"Failed to fetch activities: {e.response.status_code} {e.response.reason}")
    st.code(e.response.text[:1000] if e.response is not None else "")
    st.stop()
except requests.RequestException as e:
    st.error(f"Network error: {e}")
    st.stop()

if not activities:
    st.warning("No activities returned for this account.")
    st.stop()

# Build a dataframe so we can sort by date (most recent first)
act_df = pd.DataFrame(activities)
if "start_time" in act_df.columns:
    act_df = act_df.sort_values("start_time", ascending=False)

# --- Activity picker -------------------------------------------------------
st.subheader("1. Pick an activity")

def _label(row) -> str:
    name = row.get("name", "(unnamed)")
    start = fmt_activity_time(row.get("start_time"))
    return f"{name} — {start}" if start else name

options = {_label(row): row for _, row in act_df.iterrows()}
choice = st.selectbox("Activity", list(options.keys()))
selected = options[choice]
activity_id = selected["id"]
activity_name = selected.get("name", "(unnamed)")

c1, c2, c3 = st.columns(3)
c1.metric("Activity Name", activity_name)
c2.metric("Activity ID", activity_id)
c3.metric("Start", fmt_activity_time(selected.get("start_time")) or "—")

# --- Athletes in activity --------------------------------------------------
st.subheader("2. Athletes in this activity")

try:
    with st.spinner("Loading athletes..."):
        athletes = fetch_athletes_in_activity(base_url, token, activity_id)
except requests.HTTPError as e:
    # The Catapult API returns 404 when no athletes are found for an activity
    if e.response is not None and e.response.status_code == 404:
        st.info("No athletes found for this activity.")
        st.stop()
    st.error(f"Failed to fetch athletes: {e.response.status_code} {e.response.reason}")
    st.code(e.response.text[:1000] if e.response is not None else "")
    st.stop()
except requests.RequestException as e:
    st.error(f"Network error: {e}")
    st.stop()

if not athletes:
    st.info("No athletes found for this activity.")
    st.stop()

# Normalise into the exact columns requested + a few helpful extras
rows = []
for a in athletes:
    first = a.get("first_name", "") or ""
    last = a.get("last_name", "") or ""
    full = (first + " " + last).strip() or a.get("name", "")
    rows.append({
        "Activity ID": activity_id,
        "Activity Name": activity_name,
        "Athlete ID": a.get("id", ""),
        "Athlete Name": full,
        "Jersey": a.get("jersey", ""),
        "Position": ", ".join(
            t.get("tag_name", "")
            for t in (a.get("tags") or [])
            if t.get("tag_type_name") == "Position"
        ),
    })

result_df = pd.DataFrame(rows)

st.dataframe(result_df, use_container_width=True, hide_index=True)
st.caption(f"{len(result_df)} athlete(s) in this activity.")

# --- Download --------------------------------------------------------------
csv = result_df.to_csv(index=False).encode("utf-8")
safe_name = "".join(c if c.isalnum() else "_" for c in activity_name)[:60]
st.download_button(
    "⬇️ Download as CSV",
    data=csv,
    file_name=f"athletes_in_{safe_name}.csv",
    mime="text/csv",
)
