EPL Team Points Comparison Tool
================================

Overview
--------
Interactive desktop app (Tkinter) to compare cumulative Premier League points over a season for any two teams. Data is fetched live from the football-data.org v4 API.

Features
--------
- GUI with dropdowns for Season, Team 1, Team 2
- Seasons loaded dynamically from API (current + last 2 completed)
- Teams loaded dynamically for the selected season
- Cumulative points comparison plot for two teams
- Fields disabled until a valid API key is provided
- Visual loading indicator during API calls

Requirements
------------
- Python 3.10+
- Packages:
  - pandas
  - matplotlib
  - requests

Install
-------
```bash
pip install -r requirements.txt
```

API Key
-------
Sign up for a free API key at `https://www.football-data.org/`. The key is required to access the Premier League endpoints.

How to Run
----------
```bash
python script.py
```
Steps:
1. Enter your football-data.org API key and click OK.
2. Choose a season from the dropdown (only current + last two seasons).
3. Select two teams.
4. Click "Compare Teams" to show the cumulative points plot.

Screenshots
----------
Place your screenshots in `docs/screenshots/` using these filenames (or update the paths below):

![API key prompt](docs/screenshots/1.png)
![Team selection](docs/screenshots/2.png)
![Comparison plot](docs/screenshots/3.png)

Techniques and Design
---------------------
- Modular functions for fetching seasons, teams, schedule, and plotting.
- Robust input parsing for season labels (e.g., "2024-2025").
- API requests with headers and error handling (401/other HTTP errors).
- Data processing with pandas to compute match-by-match cumulative points.
- Matplotlib for the time-series visualization.
- Tkinter for a responsive desktop UI (comboboxes, buttons, state control, loader).

Data Source
-----------
- All data is fetched from the `football-data.org` v4 API.
  - Matches: `GET /v4/competitions/PL/matches?season={year}`
  - Teams: `GET /v4/competitions/PL/teams?season={year}`
  - Competition details (seasons): `GET /v4/competitions/PL`

Notes
-----
- Free tier typically provides recent seasons.
- If the API rate limit is exceeded or the key is invalid, the app shows an error and keeps fields disabled.


