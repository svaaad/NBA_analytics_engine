import cloudscraper
import pandas as pd
from io import StringIO

scraper = cloudscraper.create_scraper()
resp = scraper.get('https://www.basketball-reference.com/teams/BOS/2024/gamelog/')
dfs = pd.read_html(StringIO(resp.text), match='Date')
df = dfs[0]

new_cols = []
for col in df.columns:
    lvl0 = str(col[0])
    lvl1 = str(col[-1])
    if lvl1.startswith('Unnamed'):
        new_cols.append(lvl0)
    elif lvl0.startswith('Unnamed'):
        new_cols.append(lvl1)
    else:
        new_cols.append(f"{lvl0}_{lvl1}")
df.columns = new_cols

df = df[df['Rk'] != 'Rk'].copy()

# Filter opponent
opp_col = 'Opp'
t2 = 'NYK'
df = df[df[opp_col] == t2].copy()

home_away_col = 'Unnamed: 3_level_0'

STAT_COLS = ['FG', 'FGA', 'FG%', '3P', '3PA', '3P%',
             'FT', 'FTA', 'FT%', 'ORB', 'DRB', 'TRB',
             'AST', 'STL', 'BLK', 'TOV', 'PF']

results = []
for _, row in df.iterrows():
    date_str = str(row.get('Date', '')).strip()
    
    tm_pts = int(float(row['Score_Tm']))
    opp_pts = int(float(row['Score_Opp']))
    
    is_away = str(row.get(home_away_col, '')).strip() == '@'
    
    if is_away:
        home_team, away_team = t2, 'BOS'
        home_score, away_score = opp_pts, tm_pts
    else:
        home_team, away_team = 'BOS', t2
        home_score, away_score = tm_pts, opp_pts
        
    winner = home_team if home_score > away_score else away_team
    
    t1_stats = {}
    for sc in STAT_COLS:
        c = f"Team_{sc}"
        if c in df.columns:
            t1_stats[sc] = float(row[c])
            
    results.append({
        'date': date_str,
        'home': home_team,
        'away': away_team,
        'home_score': home_score,
        'away_score': away_score,
        'winner': winner,
        't1_stats': t1_stats
    })
    
import json
print(json.dumps(results, indent=2))
