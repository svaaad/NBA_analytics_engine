# NBA Prediction Engine - System Documentation

## 1. Project Overview
The NBA Prediction Engine is a full-stack machine learning application designed to predict the outcomes of NBA matchups. It leverages advanced basketball statistics, rolling performance metrics, and a gradient-boosted decision tree model to provide high-accuracy win probabilities.

---

## 2. System Architecture

The engine is divided into four main layers:

### A. Data Collection Layer (`bball_ref_scraper.py`)
This layer is responsible for gathering real-time data from external sources.
- **Source**: Basketball-Reference.com.
- **Process**: 
    1. Fetches both Basic and Advanced game logs for all 30 NBA teams.
    2. Uses `cloudscraper` to bypass bot-detection mechanisms.
    3. Merges different statistical tables into a unified dataset.
    4. Calculates **Rolling Averages** (typically the last 10 games) to capture "current form" rather than seasonal averages.
    5. Saves processed data to `team_form.json`.

### B. Machine Learning Layer (`nba_advanced_predictor.pkl`)
The "brain" of the engine.
- **Model Type**: XGBoost (Extreme Gradient Boosting).
- **Features**: Uses a combination of offensive rating, defensive rating, pace, true shooting percentage, and traditional stats (PTS, REB, AST).
- **Input**: A feature vector representing the Home Team's form vs. the Away Team's form.
- **Output**: Binary classification (Win/Loss) and a probability score.

### C. Backend API Layer (`app.py`)
The bridge between the data/model and the user interface.
- **Framework**: Flask.
- **Endpoints**:
    - `/api/teams`: Returns the list of valid NBA team abbreviations.
    - `/api/predict`: Accepts a JSON payload with `home_team` and `away_team`. It retrieves their latest stats from `team_form.json`, formats them for the model, runs the inference, and returns the result.

### D. Frontend Interface (`templates/` & `static/`)
A premium, cinematic web interface for user interaction.
- **Structure**: Semantic HTML5.
- **Styling**: Vanilla CSS3 with a focus on dark-mode aesthetics, glassmorphism, and responsive layouts.
- **Logic**: Vanilla JavaScript (ES6+) for handling API requests and dynamic UI updates (charts/matchup visualizations).

---

## 3. Script Catalog

| Script | Description |
| :--- | :--- |
| `app.py` | The main Flask application server. Handles routing and model inference. |
| `bball_ref_scraper.py` | The data acquisition script. Connects to Basketball Reference to refresh team stats. |
| `test_predictor.py` | A CLI utility to run manual predictions for testing purposes. |
| `check_tables.py` | A debugging utility used to inspect HTML table IDs on the source website. |
| `requirements.txt` | Defines the Python environment dependencies. |

---

## 4. Technology Stack

### Core Backend
- **Python**: The primary language for data science and web serving.
- **Flask**: A lightweight WSGI web application framework.
- **XGBoost**: A high-performance library for gradient-boosted decision trees, chosen for its speed and accuracy in tabular data classification.
- **Pandas**: The industry-standard library for data manipulation, used for cleaning and calculating rolling stats.

### Data Acquisition
- **Cloudscraper**: A Python module to bypass Cloudflare's anti-bot page, ensuring the scraper remains functional.
- **LXML**: A high-performance XML/HTML parsing library used by Pandas to read web tables.

### Frontend
- **HTML5/CSS3**: Used for structure and a premium, modern visual design.
- **JavaScript (Async/Fetch)**: Used to communicate with the Flask API without refreshing the page.

---

## 5. Data Flow Diagram
1. **Scraper** -> Requests data from BBRef -> Processes into Rolling Stats -> Saves to **JSON**.
2. **User** -> Selects teams in **Browser** -> Sends POST request to **Flask**.
3. **Flask** -> Loads **JSON Stats** -> Loads **XGBoost Model** -> Runs Prediction.
4. **Flask** -> Sends Prediction & Probabilities back to **Browser**.
5. **Browser** -> Displays result to **User** with visual metrics.
