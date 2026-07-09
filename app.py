from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import json
import pickle
import pandas as pd
import os
import datetime

app = Flask(__name__)
CORS(app) # Allow cross-origin requests

def load_data():
    model_path = 'nba_advanced_predictor.pkl'
    json_path = 'team_form.json'
    
    if not os.path.exists(model_path) or not os.path.exists(json_path):
        return None, None
        
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
        
    with open(json_path, 'r') as f:
        team_stats = json.load(f)
        
    return model, team_stats

# Hardcoded for the frontend since there are exactly 30
TEAM_LIST = sorted([
    'ATL', 'BOS', 'BRK', 'CHO', 'CHI', 'CLE', 'DAL', 'DEN', 'DET', 'GSW',
    'HOU', 'IND', 'LAC', 'LAL', 'MEM', 'MIA', 'MIL', 'MIN', 'NOP', 'NYK',
    'OKC', 'ORL', 'PHI', 'PHO', 'POR', 'SAC', 'SAS', 'TOR', 'UTA', 'WAS'
])


def generate_upcoming_schedule():
    """
    Returns the real 2026 NBA Playoff upcoming games (next 2 days).
    """
    today = datetime.date.today()

    # Real 2026 NBA Playoff schedule
    PLAYOFF_GAMES = [
        {
            'date': datetime.date(2026, 5, 23),
            'away_team': 'NYK',
            'home_team': 'CLE',
            'time': '8:00 PM ET',
            'series': 'ECF · Game 3',
            'network': 'ABC',
        },
        {
            'date': datetime.date(2026, 5, 24),
            'away_team': 'OKC',
            'home_team': 'SAS',
            'time': '8:00 PM ET',
            'series': 'WCF · Game 4',
            'network': 'NBC',
        },
    ]

    # Group by day, only include the next 2 days from today
    cutoff = today + datetime.timedelta(days=2)
    days_map = {}
    for game in PLAYOFF_GAMES:
        if today <= game['date'] < cutoff:
            d = game['date']
            if d not in days_map:
                days_map[d] = []
            days_map[d].append(game)

    days = []
    for d in sorted(days_map.keys()):
        if d == today:
            prefix = 'Today'
        elif d == today + datetime.timedelta(days=1):
            prefix = 'Tomorrow'
        else:
            prefix = d.strftime('%A')
        label = prefix + ' \u2014 ' + d.strftime('%A, %B %d').replace(' 0', ' ')
        games = [
            {
                'away_team': g['away_team'],
                'home_team': g['home_team'],
                'time': g['time'],
                'series': g.get('series', ''),
                'network': g.get('network', ''),
            }
            for g in days_map[d]
        ]
        days.append({'label': label, 'games': games})

    return days


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upcoming')
def upcoming():
    return render_template('upcoming.html')

@app.route('/game/<away_team>/<home_team>')
def game_detail(away_team, home_team):
    return render_template('game_detail.html', away_team=away_team, home_team=home_team)

@app.route('/api/teams', methods=['GET'])
def get_teams():
    return jsonify(TEAM_LIST)

@app.route('/api/upcoming-games', methods=['GET'])
def upcoming_games():
    days = generate_upcoming_schedule()
    return jsonify({'days': days})

# Basketball-Reference abbreviation → schedule page abbreviation mapping
# (some teams use different codes on their schedule URLs)
BREF_SCHED_ABBR = {
    'BRK': 'BRK', 'CHO': 'CHO', 'NOP': 'NOP',
}

def _bref_abbr(team):
    return BREF_SCHED_ABBR.get(team, team)

@app.route('/api/h2h/<team1>/<team2>', methods=['GET'])
def head_to_head(team1, team2):
    """
    Scrapes Basketball-Reference to find every game team1 played
    in the past 10 seasons and filters for matchups against team2.
    Returns game results plus box-score stats for manual analysis.
    """
    try:
        import cloudscraper
        from io import StringIO
        import time as _time

        scraper = cloudscraper.create_scraper()
        current_year = datetime.date.today().year
        # NBA season year = year the season ends (e.g. 2025-26 → 2026)
        seasons = list(range(current_year, current_year - 5, -1))

        results = []
        t1 = team1.upper()
        t2 = team2.upper()

        # Stats columns to extract from the game log
        STAT_COLS = ['FG', 'FGA', 'FG%', '3P', '3PA', '3P%',
                     'FT', 'FTA', 'FT%', 'ORB', 'DRB', 'TRB',
                     'AST', 'STL', 'BLK', 'TOV', 'PF']

        for season_year in seasons:
            url = f"https://www.basketball-reference.com/teams/{_bref_abbr(t1)}/{season_year}/gamelog/"
            try:
                resp = scraper.get(url, timeout=12)
                if resp.status_code != 200:
                    continue
                dfs = pd.read_html(StringIO(resp.text), match="Date")
                if not dfs:
                    continue
                df = dfs[0]

                # Flatten MultiIndex and disambiguate duplicate columns (like 'Opp')
                if df.columns.nlevels > 1:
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

                # Drop repeated header rows
                if 'Rk' in df.columns:
                    df = df[df['Rk'] != 'Rk'].copy()

                # Opponent column is now simply 'Opp' or 'Opponent'
                opp_col = 'Opp'
                if opp_col not in df.columns and 'Opponent' in df.columns:
                    opp_col = 'Opponent'
                    
                if opp_col not in df.columns:
                    continue

                df = df[df[opp_col] == t2].copy()
                if df.empty:
                    continue

                # Determine home/away column (should be 'Unnamed: 3_level_0' or 'Unnamed: 5_level_1' usually converted to level 0)
                home_away_col = None
                for candidate in ['Unnamed: 3_level_0', 'Unnamed: 5_level_1', 'H/A', '\xa0', 'X']:
                    if candidate in df.columns:
                        home_away_col = candidate
                        break
                if home_away_col is None:
                    for col in df.columns:
                        vals = df[col].dropna().astype(str)
                        if set(vals.unique()).issubset({'@', '', 'nan', 'N/A'}):
                            home_away_col = col
                            break

                for _, row in df.iterrows():
                    try:
                        date_str = str(row.get('Date', '')).strip()
                        if not date_str or date_str.lower() in ('nan', 'date'):
                            continue

                        tm_pts  = None
                        opp_pts = None
                        if 'Score_Tm' in df.columns:
                            try: tm_pts = int(float(row['Score_Tm']))
                            except: pass
                        if 'Score_Opp' in df.columns:
                            try: opp_pts = int(float(row['Score_Opp']))
                            except: pass

                        is_away = False
                        if home_away_col:
                            is_away = str(row.get(home_away_col, '')).strip() == '@'

                        if is_away:
                            home_team, away_team = t2, t1
                            home_score, away_score = opp_pts, tm_pts
                        else:
                            home_team, away_team = t1, t2
                            home_score, away_score = tm_pts, opp_pts

                        winner = None
                        if home_score is not None and away_score is not None:
                            winner = home_team if home_score > away_score else away_team

                        # Extract box-score stats for t1
                        t1_stats = {}
                        t2_stats = {}
                        for sc in STAT_COLS:
                            c1 = f"Team_{sc}"
                            c2 = f"Opponent_{sc}"
                            if c1 in df.columns:
                                try: t1_stats[sc] = float(row[c1])
                                except: pass
                            if c2 in df.columns:
                                try: t2_stats[sc] = float(row[c2])
                                except: pass

                        results.append({
                            'date':        date_str,
                            'home':        home_team,
                            'away':        away_team,
                            'home_score':  home_score,
                            'away_score':  away_score,
                            'winner':      winner,
                            'season':      f"{season_year - 1}–{str(season_year)[-2:]}",
                            't1_stats':    t1_stats,
                            't2_stats':    t2_stats,
                        })
                    except Exception:
                        continue

                _time.sleep(3)

            except Exception:
                continue

        results.sort(key=lambda x: x['date'], reverse=True)
        return jsonify({'games': results, 'team1': t1, 'team2': t2})

    except Exception as e:
        return jsonify({'error': str(e), 'games': []}), 500

@app.route('/api/predict', methods=['POST'])
def predict_matchup():
    data = request.json
    home_team = data.get('home_team')
    away_team = data.get('away_team')

    if not home_team or not away_team:
        return jsonify({"error": "Please provide both home_team and away_team"}), 400

    model, team_stats = load_data()
    if model is None or team_stats is None:
        return jsonify({"error": "Model or Scraped data missing. Run the scraper."}), 500
        
    if home_team not in team_stats or away_team not in team_stats:
        return jsonify({"error": "Teams not found in scraped data"}), 400

    matchup_data = {'Is_Home': 1}
    for stat_name, stat_value in team_stats[home_team].items():
        matchup_data[stat_name] = stat_value
        
    for stat_name, stat_value in team_stats[away_team].items():
        matchup_data[f"{stat_name}_OPP"] = stat_value

    df_matchup = pd.DataFrame([matchup_data])
    
    # Ensure correct columns
    expected_cols = model.feature_names_in_
    for col in expected_cols:
        if col not in df_matchup.columns:
            df_matchup[col] = 0.0
            
    df_matchup = df_matchup[expected_cols]

    prediction = model.predict(df_matchup)[0]
    prob_win = None
    if hasattr(model, 'predict_proba'):
        prob_win = float(model.predict_proba(df_matchup)[0][1])

    # Also prepare the stats so that the frontend can visualize the matchup directly!
    home_viz_stats = {k: v for k, v in team_stats[home_team].items() if isinstance(v, (int, float))}
    away_viz_stats = {k: v for k, v in team_stats[away_team].items() if isinstance(v, (int, float))}

    response = {
        "home_team": home_team,
        "away_team": away_team,
        "prediction": "HOME WIN" if prediction == 1 else "AWAY WIN",
        "prob_home_win": prob_win,
        "home_stats": home_viz_stats,
        "away_stats": away_viz_stats
    }
    
    return jsonify(response)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
