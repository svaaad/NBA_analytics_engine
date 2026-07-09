import json
import pickle
import pandas as pd
import os

def test_prediction(home_team='BOS', away_team='DAL'):
    # 1. Load the trained XGBoost model
    model_path = 'nba_advanced_predictor.pkl'
    if not os.path.exists(model_path):
        print(f"Model not found at {model_path}")
        return
        
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
        
    # 2. Load the freshly scraped rolling stats
    json_path = 'team_form.json'
    if not os.path.exists(json_path):
        print(f"Stats not found at {json_path}. Please run `python bball_ref_scraper.py` first!")
        return
        
    with open(json_path, 'r') as f:
        team_stats = json.load(f)
        
    if home_team not in team_stats or away_team not in team_stats:
        print(f"Make sure {home_team} and {away_team} are in the scraped JSON data.")
        return

    print(f"--- Simulating Matchup: {away_team} @ {home_team} ---")

    # 3. Construct the feature vector for the matchup
    # Based on the model.feature_names_in_, it expects:
    # 'Is_Home', Home Stats (e.g. 'PTS_ROLL'), and Opponent Stats Data (e.g. 'PTS_ROLL_OPP')
    matchup_data = {'Is_Home': 1}
    
    # Add home team stats
    for stat_name, stat_value in team_stats[home_team].items():
        matchup_data[stat_name] = stat_value
        
    # Add away team (opponent) stats with the '_OPP' suffix
    for stat_name, stat_value in team_stats[away_team].items():
        matchup_data[f"{stat_name}_OPP"] = stat_value

    # Convert to DataFrame
    df_matchup = pd.DataFrame([matchup_data])
    
    # Reorder columns to exactly match what the XGBoost model expects
    expected_cols = model.feature_names_in_
    # Ensure all expected columns are present, fill with 0 if missing (though the scraper handles missing cols)
    for col in expected_cols:
        if col not in df_matchup.columns:
            df_matchup[col] = 0.0
            
    df_matchup = df_matchup[expected_cols]

    # 4. Make Prediction
    # predict() usually returns 1 (Home Win) or 0 (Away Win)
    prediction = model.predict(df_matchup)[0]
    
    # predict_proba() returns probabilities for [Class 0, Class 1]
    if hasattr(model, 'predict_proba'):
        prob_win = model.predict_proba(df_matchup)[0][1]
        print(f"\nPrediction: {'HOME WIN' if prediction == 1 else 'AWAY WIN'}")
        print(f"Implied Probability of {home_team} winning: {prob_win:.1%}")
    else:
        print(f"\nPrediction: {'HOME WIN' if prediction == 1 else 'AWAY WIN'}")

if __name__ == "__main__":
    # You can change these to any two NBA abbreviations (e.g., LAL vs DEN)
    test_prediction(home_team='CHO', away_team='DET')
