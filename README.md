# Catapult Activity → Athletes Viewer

A small Streamlit app that hits the **Catapult Connect API** (OpenField) and shows you which athletes participated in a given activity, along with the activity ID/name and athlete ID/name.

## Setup

```bash
pip install streamlit requests pandas
```

## Run

```bash
streamlit run catapult_activity_athletes.py
```

## How to use

1. In the sidebar, select your **region** (Asia-Pacific, North America, or EMEA — this sets the right Connect API base URL).
2. Paste your **Catapult API token** (Bearer token). Generate one in OpenField Cloud under **API Token Admin**.
3. Pick an activity from the dropdown — activities are sorted most recent first.
4. The athletes in that activity will appear in a table with:
   - Activity ID
   - Activity Name
   - Athlete ID
   - Athlete Name
   - Jersey, Position (bonus)
5. Click **Download as CSV** to save the list.

## Endpoints used

- `GET /activities` — list all activities for the account
- `GET /activities/{activity_id}/athletes` — list athletes in a specific activity

Both calls use `Authorization: Bearer <token>`. Results are cached for 5 minutes — use the **Clear cache** button in the sidebar to force a refresh.

## Notes

- The token is held only in the Streamlit session — it isn't written to disk.
- If your account has a lot of activities, the first load may take a moment. The activity list is cached after that.
- If the API returns 404 for `/activities/{id}/athletes`, the app treats it as "no athletes in this activity" (this is the documented behaviour for activities with no participants).
