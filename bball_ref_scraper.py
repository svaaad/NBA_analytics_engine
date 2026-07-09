import pandas as pd
import time
import cloudscraper
import json
from io import StringIO
from datetime import datetime, timedelta

# Basketball-Reference team abbreviations
TEAM_ABBRS = [
    'ATL', 'BOS', 'BRK', 'CHO', 'CHI', 'CLE', 'DAL', 'DEN', 'DET', 'GSW',
    'HOU', 'IND', 'LAC', 'LAL', 'MEM', 'MIA', 'MIL', 'MIN', 'NOP', 'NYK',
    'OKC', 'ORL', 'PHI', 'PHO', 'POR', 'SAC', 'SAS', 'TOR', 'UTA', 'WAS'
]

# The columns expected by your XGBoost model based on your snippet
STATS_COLS = [
    'PTS', 'FGM', 'FGA', 'FG_PCT', 'FG3M', 'FG3A', 'FG3_PCT',
    'FTM', 'FTA', 'FT_PCT', 'OREB', 'DREB', 'REB', 'AST', 
    'STL', 'BLK', 'TOV', 'PF', 'PLUS_MINUS',
    'OFF_RATING', 'DEF_RATING', 'PACE', 'TS_PCT', 'AST_TO', 'REB_PCT'
]

# Basketball-Reference column mapping to match your expected stats (Approximate match)
# You may need to tune these mappings based on exactly what columns are extracted
COLUMN_MAPPING = {
    'Tm': 'PTS',
    'FG': 'FGM',
    'FGA': 'FGA',
    'FG%': 'FG_PCT',
    '3P': 'FG3M',
    '3PA': 'FG3A',
    '3P%': 'FG3_PCT',
    'FT': 'FTM',
    'FTA': 'FTA',
    'FT%': 'FT_PCT',
    'ORB': 'OREB',
    'DRB': 'DREB',
    'TRB': 'REB',
    'AST': 'AST',
    'STL': 'STL',
    'BLK': 'BLK',
    'TOV': 'TOV',
    'PF': 'PF',
    '+/-': 'PLUS_MINUS',
    'ORtg': 'OFF_RATING',
    'DRtg': 'DEF_RATING',
    'Pace': 'PACE',
    'TS%': 'TS_PCT',
    'AST/TO': 'AST_TO',
    'TRB%': 'REB_PCT'
}

ROLLING_WINDOW = 10
YEAR = 2026 # Update depending on the current season

def scrape_team_data(team, year):
    scraper = cloudscraper.create_scraper() # Instantiates cloudscraper for bot bypass
    
    # 1. Fetch Basic Logs
    basic_url = f"https://www.basketball-reference.com/teams/{team}/{year}/gamelog/"
    response_basic = scraper.get(basic_url)
    response_basic.raise_for_status()
        
    # Read tables and grab the first one (usually the regular season log)
    basic_dfs = pd.read_html(StringIO(response_basic.text), match="Date")
    basic_df = basic_dfs[0]
    
    # Flatten MultiIndex columns if present
    if basic_df.columns.nlevels > 1:
        basic_df.columns = [col[-1] if not str(col[-1]).startswith('Unnamed') else col[0] for col in basic_df.columns]
        
    # Calculate PLUS_MINUS before dropping identical columns (Opponent Points)
    if 'Tm' in basic_df.columns and 'Opp' in basic_df.columns:
        if isinstance(basic_df['Opp'], pd.DataFrame):
            opp_pts = pd.to_numeric(basic_df['Opp'].iloc[:, 1], errors='coerce')
        else:
            opp_pts = pd.to_numeric(basic_df['Opp'], errors='coerce')
        basic_df['PLUS_MINUS'] = pd.to_numeric(basic_df['Tm'], errors='coerce') - opp_pts
        
    # Keep only the first occurrence to drop Opponent's identical stat columns
    basic_df = basic_df.loc[:, ~basic_df.columns.duplicated()].copy()
        
    # Drop intermediate headers that BBRef inserts every 20 games
    if 'Rk' in basic_df.columns:
        basic_df = basic_df[basic_df['Rk'] != 'Rk'].copy() 
    
    time.sleep(3.5) # RATE LIMITING
    
    # 2. Fetch Advanced Logs
    adv_url = f"https://www.basketball-reference.com/teams/{team}/{year}/gamelog-advanced/"
    response_adv = scraper.get(adv_url)
    response_adv.raise_for_status()
        
    adv_dfs = pd.read_html(StringIO(response_adv.text), match="Date")
    adv_df = adv_dfs[0]
    
    # Flatten MultiIndex columns
    if adv_df.columns.nlevels > 1:
        adv_df.columns = [col[-1] if not str(col[-1]).startswith('Unnamed') else col[0] for col in adv_df.columns]
        
    # Keep only the first occurrence for advanced stats as well
    adv_df = adv_df.loc[:, ~adv_df.columns.duplicated()].copy()
        
    if 'Rk' in adv_df.columns:
        adv_df = adv_df[adv_df['Rk'] != 'Rk'].copy()
        
    return basic_df, adv_df

def run_scraper_pipeline():
    current_stats = {}
    
    for team in TEAM_ABBRS:
        print(f"Scraping logs for {team}...")
        try:
            basic_df, adv_df = scrape_team_data(team, YEAR)
            
            # Combine basic and advanced on Date column
            df = pd.merge(basic_df, adv_df, on="Date", suffixes=("", "_adv"))
            
            # Rename columns to match the XGBoost model's requirement
            # and ignore errors if some mapped columns are missing
            df = df.rename(columns=COLUMN_MAPPING)
            
            # Convert stats to numeric (since they come through clean HTML as strings/objects)
            for col in STATS_COLS:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                else:
                    # In case of missing mapped columns
                    df[col] = 0.0
                    
            # Calculate AST/TO if missing natively
            df['AST_TO'] = df['AST'] / df['TOV'].replace(0, 1)
                    
            # Calculate rolling window
            last_stats = df[STATS_COLS].rolling(window=ROLLING_WINDOW, min_periods=1).mean().iloc[-1].to_dict()
            
            # Save format
            current_stats[str(team)] = {f"{k}_ROLL": v for k, v in last_stats.items()}
            
        except Exception as e:
            print(f"Failed to scrape data for {team}: {e}")
            # Ensure sleep runs even on failure
            time.sleep(3.5)

    with open('team_form.json', 'w') as f:
        json.dump(current_stats, f, indent=4)
    print("Saved team_form.json")

if __name__ == "__main__":
    run_scraper_pipeline()
    
