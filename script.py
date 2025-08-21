# --------------------------------------------
# EPL Team Points Comparison Tool
# --------------------------------------------

import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import matplotlib.pyplot as plt
import requests

# Global variable for API key
FOOTBALL_API_KEY = ""


def _parse_season_to_int(season_str: str) -> int:
    """Parse season input to starting year integer, e.g., '2023-2024' -> 2023, '2023' -> 2023."""
    if not season_str:
        raise ValueError("Season must be provided for EPL mode")
    digits = ''.join(ch for ch in season_str if ch.isdigit())
    if len(digits) < 4:
        raise ValueError(f"Cannot parse season from: {season_str}")
    return int(digits[:4])


def epl_read_schedule_football_data(season: int) -> pd.DataFrame:
    """Read EPL schedule using football-data.org API (finished matches only)."""
    global FOOTBALL_API_KEY
    url = f"https://api.football-data.org/v4/competitions/PL/matches?season={season}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "application/json",
    }
    if FOOTBALL_API_KEY:
        headers["X-Auth-Token"] = FOOTBALL_API_KEY

    response = requests.get(url, headers=headers, timeout=30)
    if response.status_code == 401:
        raise RuntimeError("Unauthorized: Invalid or missing API key for football-data.org")
    if response.status_code != 200:
        raise RuntimeError(f"football-data.org API error: HTTP {response.status_code}")

    data = response.json()
    matches = data.get("matches", [])
    if not matches:
        raise RuntimeError("football-data.org API returned no matches")

    df = pd.DataFrame(matches)
    schedule = pd.DataFrame({
        "date": pd.to_datetime(df["utcDate"]),
        "home_team": df["homeTeam"].apply(lambda x: x.get("name", "")),
        "away_team": df["awayTeam"].apply(lambda x: x.get("name", "")),
        "home_score": df["score"].apply(lambda x: x.get("fullTime", {}).get("home")),
        "away_score": df["score"].apply(lambda x: x.get("fullTime", {}).get("away")),
        "status": df["status"],
    })

    finished_matches = schedule[schedule["status"] == "FINISHED"].sort_values("date")
    if finished_matches.empty:
        raise RuntimeError("No finished matches available for the selected season")
    return finished_matches





def epl_read_schedule(season: int) -> pd.DataFrame:
    """Read EPL schedule for a given season with fallback options."""
    return epl_read_schedule_football_data(season)


def epl_team_cumulative_points(schedule: pd.DataFrame, team: str) -> pd.DataFrame:
    """Compute cumulative points over the season for a team from a schedule DataFrame."""
    if schedule.empty:
        return pd.DataFrame(columns=['date', 'cumulative_points'])
    team_matches = schedule[(schedule['home_team'] == team) | (schedule['away_team'] == team)].copy()
    # Keep only played matches with scores
    team_matches = team_matches[pd.notna(team_matches['home_score']) & pd.notna(team_matches['away_score'])]

    def calculate_points(row: pd.Series) -> int:
        if row['home_team'] == team:
            if row['home_score'] > row['away_score']:
                return 3
            if row['home_score'] == row['away_score']:
                return 1
            return 0
        else:
            if row['away_score'] > row['home_score']:
                return 3
            if row['away_score'] == row['home_score']:
                return 1
            return 0

    team_matches['points'] = team_matches.apply(calculate_points, axis=1)
    team_matches['cumulative_points'] = team_matches['points'].cumsum()
    return team_matches[['date', 'cumulative_points']]


def plot_epl_points(season_label: str, team1: str, team2: str, team1_progress: pd.DataFrame, team2_progress: pd.DataFrame) -> None:
    """Plot cumulative points over time for two EPL teams."""
    if team1_progress.empty and team2_progress.empty:
        print("No EPL data to plot.")
        return
    fig, ax = plt.subplots(figsize=(12, 5))
    if not team1_progress.empty:
        ax.plot(team1_progress['date'], team1_progress['cumulative_points'], label=team1, marker='o')
    if not team2_progress.empty:
        ax.plot(team2_progress['date'], team2_progress['cumulative_points'], label=team2, marker='o')
    ax.set_title(f'EPL cumulative points: {team1} vs {team2} ({season_label})')
    ax.set_xlabel('Date')
    ax.set_ylabel('Cumulative Points')
    ax.legend()
    ax.grid(True, linestyle='--', alpha=0.3)
    plt.tight_layout()
    plt.show()


def fetch_epl_teams_from_api(season: int) -> list[str]:
    """Fetch EPL teams for a given season from football-data.org API and return list of team names."""
    global FOOTBALL_API_KEY
    url = f"https://api.football-data.org/v4/competitions/PL/teams?season={season}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Accept": "application/json",
    }
    if FOOTBALL_API_KEY:
        headers["X-Auth-Token"] = FOOTBALL_API_KEY
    resp = requests.get(url, headers=headers, timeout=30)
    if resp.status_code == 200:
        data = resp.json()
        teams = data.get("teams", [])
        names = [team.get("name", "") for team in teams if team.get("name")]
        # Sort for better UX
        return sorted(names)
    if resp.status_code == 401:
        raise RuntimeError("Unauthorized: Invalid or missing API key for football-data.org")
    raise RuntimeError(f"Failed to fetch teams (status {resp.status_code})")


def fetch_epl_seasons_from_api() -> list[str]:
    """Fetch available EPL seasons from football-data.org and return only current + last 2 completed."""
    global FOOTBALL_API_KEY
    url = "https://api.football-data.org/v4/competitions/PL"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
    }
    if FOOTBALL_API_KEY:
        headers["X-Auth-Token"] = FOOTBALL_API_KEY
    resp = requests.get(url, headers=headers, timeout=30)
    if resp.status_code != 200:
        raise RuntimeError(f"Failed to fetch seasons (status {resp.status_code})")
    data = resp.json()

    seasons = []
    if isinstance(data, dict) and "seasons" in data and isinstance(data["seasons"], list):
        for s in data["seasons"]:
            # Prefer startDate if present
            start_date = s.get("startDate") or s.get("start_year")
            if start_date and len(start_date) >= 4:
                year = int(start_date[:4])
                seasons.append(f"{year}-{year+1}")
    # Fallback: derive from currentSeason only
    if not seasons and "currentSeason" in data:
        cur = data["currentSeason"]
        start_date = cur.get("startDate")
        if start_date and len(start_date) >= 4:
            year = int(start_date[:4])
            seasons = [f"{year}-{year+1}", f"{year-1}-{year}"]

    # Deduplicate and sort desc by start year
    seasons = sorted(set(seasons), key=lambda lab: int(lab[:4]), reverse=True)
    if not seasons:
        raise RuntimeError("No seasons available from API")
    
    # Only return current season and last 2 completed seasons
    seasons = seasons[:3]
    return seasons


def create_gui() -> None:
    """Create the main GUI window with dropdowns and inputs."""
    # Create main window
    root = tk.Tk()
    root.title("EPL Team Points Comparison Tool")
    root.geometry("600x600")
    root.resizable(False, False)
    root.eval('tk::PlaceWindow . center')

    main_frame = ttk.Frame(root, padding="20")
    main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

    title_label = ttk.Label(main_frame, text="EPL Team Points Comparison", font=("Arial", 16, "bold"))
    title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))

    # API Key input
    ttk.Label(main_frame, text="API Key (football-data.org):").grid(row=1, column=0, sticky=tk.W, pady=5)
    api_key_var = tk.StringVar()
    api_key_entry = ttk.Entry(main_frame, textvariable=api_key_var, width=30, show="*")
    api_key_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5, padx=(10, 5))
    
    # OK button for API key
    ok_button = ttk.Button(main_frame, text="OK", width=8)
    ok_button.grid(row=1, column=2, sticky=(tk.W, tk.E), pady=5)

    api_help = ttk.Label(
        main_frame,
        text="Get a free key: https://www.football-data.org/",
        font=("Arial", 8), foreground="blue"
    )
    api_help.grid(row=2, column=0, columnspan=3, pady=(0, 10))

    # Season selection
    ttk.Label(main_frame, text="Season:").grid(row=3, column=0, sticky=tk.W, pady=5)
    season_var = tk.StringVar()
    season_combo = ttk.Combobox(main_frame, textvariable=season_var, state="disabled", width=20)
    season_combo.grid(row=3, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))

    # Teams
    ttk.Label(main_frame, text="Team 1:").grid(row=4, column=0, sticky=tk.W, pady=5)
    team1_var = tk.StringVar()
    team1_combo = ttk.Combobox(main_frame, textvariable=team1_var, state="disabled", width=34)
    team1_combo.grid(row=4, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))

    ttk.Label(main_frame, text="Team 2:").grid(row=5, column=0, sticky=tk.W, pady=5)
    team2_var = tk.StringVar()
    team2_combo = ttk.Combobox(main_frame, textvariable=team2_var, state="disabled", width=34)
    team2_combo.grid(row=5, column=1, columnspan=2, sticky=(tk.W, tk.E), pady=5, padx=(10, 0))

    # Circular loader (using a simple rotating text for now)
    loader_label = ttk.Label(main_frame, text="", font=("Arial", 10))
    loader_label.grid(row=6, column=0, columnspan=3, pady=(6, 0))

    # Status label
    status_label = ttk.Label(main_frame, text="Enter API key and click OK to start", font=("Arial", 9))
    status_label.grid(row=7, column=0, columnspan=3, pady=(6, 0))

    def start_loader():
        """Start the circular loader animation"""
        loader_label.config(text="⏳ Loading...")
        root.update_idletasks()
    
    def stop_loader():
        """Stop the circular loader animation"""
        loader_label.config(text="")
        root.update_idletasks()

    def enable_fields():
        """Enable all input fields after successful API key validation"""
        season_combo.config(state="readonly")
        team1_combo.config(state="readonly")
        team2_combo.config(state="readonly")
        status_label.config(text="Fields enabled - select season and teams")

    def disable_fields():
        """Disable all input fields"""
        season_combo.config(state="disabled")
        team1_combo.config(state="disabled")
        team2_combo.config(state="disabled")
        season_var.set("")
        team1_var.set("")
        team2_var.set("")

    def refresh_seasons():
        """Fetch seasons from API and populate dropdown"""
        start_loader()
        status_label.config(text="Fetching seasons...")
        root.update_idletasks()
        
        try:
            seasons = fetch_epl_seasons_from_api()
            season_combo['values'] = seasons
            if seasons:
                season_var.set(seasons[0])
            status_label.config(text=f"Loaded {len(seasons)} seasons from API")
            # After loading seasons, also load teams for selected season
            refresh_teams()
        except Exception as e:
            status_label.config(text=f"Failed to load seasons: {str(e)}")
            disable_fields()
        finally:
            stop_loader()

    def refresh_teams(*_args):
        """Fetch teams for selected season"""
        season_label = season_var.get()
        if not season_label:
            return
        
        start_loader()
        status_label.config(text="Fetching teams...")
        root.update_idletasks()
        
        try:
            season_year = _parse_season_to_int(season_label)
            teams = fetch_epl_teams_from_api(season_year)
            team1_combo['values'] = teams
            team2_combo['values'] = teams
            if teams:
                default1 = 'Arsenal FC' if 'Arsenal FC' in teams else teams[0]
                default2 = 'Manchester City FC' if 'Manchester City FC' in teams else (teams[1] if len(teams) > 1 else teams[0])
                team1_var.set(default1)
                team2_var.set(default2)
            status_label.config(text=f"Loaded {len(teams)} teams for {season_label}")
        except Exception as e:
            status_label.config(text=f"Failed to load teams: {str(e)}")
        finally:
            stop_loader()

    def on_ok_click():
        """Handle OK button click to validate API key and enable fields"""
        api_key = api_key_var.get().strip()
        if not api_key:
            messagebox.showerror("Error", "Please enter an API key")
            return
        
        # Set API key globally
        global FOOTBALL_API_KEY
        FOOTBALL_API_KEY = api_key
        
        # Try to fetch seasons to validate API key
        refresh_seasons()
        
        # If successful, enable fields
        try:
            seasons = fetch_epl_seasons_from_api()
            if seasons:
                enable_fields()
        except Exception as e:
            status_label.config(text=f"Invalid API key: {str(e)}")
            disable_fields()

    # Triggers
    season_combo.bind("<<ComboboxSelected>>", refresh_teams)
    ok_button.config(command=on_ok_click)
    api_key_entry.bind("<Return>", lambda e: on_ok_click())

    def compare_teams():
        season = season_var.get()
        team1 = team1_var.get()
        team2 = team2_var.get()
        api_key = api_key_var.get().strip()
        if not season or not team1 or not team2:
            messagebox.showerror("Error", "Please select all fields")
            return
        if team1 == team2:
            messagebox.showerror("Error", "Please select two different teams")
            return
        root.destroy()
        run_comparison(season, team1, team2, api_key)

    compare_btn = ttk.Button(main_frame, text="Compare Teams", command=compare_teams)
    compare_btn.grid(row=8, column=0, columnspan=3, pady=20)

    main_frame.columnconfigure(1, weight=1)

    # Initially disable all fields
    disable_fields()

    root.mainloop()


def run_comparison(season: str, team1: str, team2: str, api_key: str = "") -> None:
    """Run the EPL comparison with the selected parameters."""
    print(f"Comparing EPL cumulative points for {team1} vs {team2} in {season}")
    
    # Set global API key for this session
    global FOOTBALL_API_KEY
    if api_key:
        FOOTBALL_API_KEY = api_key
        print("Using provided API key for football-data.org")
    
    season_start_year = _parse_season_to_int(season)
    schedule = epl_read_schedule(season_start_year)
    team1_progress = epl_team_cumulative_points(schedule, team1)
    team2_progress = epl_team_cumulative_points(schedule, team2)
    
    print(f"\n{team1} points progression:")
    print(team1_progress.head())
    print(f"\n{team2} points progression:")
    print(team2_progress.head())
    
    plot_epl_points(season, team1, team2, team1_progress, team2_progress)


def main() -> None:
    """Main function that launches the GUI."""
    create_gui()


if __name__ == "__main__":
    main()
