# 🏀 NBA Prediction Engine

A modern, full-stack machine learning application designed to predict the outcomes of NBA matchups. It leverages advanced basketball statistics, rolling performance metrics, and a gradient-boosted decision tree model (XGBoost) to calculate high-accuracy win probabilities.

---

## 🚀 Quick Start

### 1. Clone & Setup Environment
Ensure you have Python 3.8+ installed. Navigate to the project directory and install the required dependencies:
```bash
pip install -r requirements.txt
```

### 2. Refresh Basketball Statistics (Optional)
The system uses rolling performance averages (last 10 games) scraped from Basketball-Reference. To fetch the latest stats and rebuild the local database (`team_form.json`), run:
```bash
python bball_ref_scraper.py
```

### 3. Launch the Web Application
Start the Flask backend server:
```bash
python app.py
```
Once started, open your web browser and navigate to:
**`http://127.0.0.1:5000`**

### 4. CLI Matchup Testing
You can also run quick manual simulations directly from the command line:
```bash
python test_predictor.py
```

---

## 🛠️ System Architecture

The project consists of four main layers:

*   **Data Collection (`bball_ref_scraper.py`)**: Fetches game logs using `cloudscraper` to bypass bot protection, cleans the statistical tables via Pandas, and computes rolling average vectors saved to `team_form.json`.
*   **Machine Learning (`nba_advanced_predictor.pkl`)**: An XGBoost model trained on historic team matchups using offensive/defensive ratings, true shooting percentage, pace, and traditional stats.
*   **Backend API (`app.py`)**: A Flask application serving endpoints like `/api/predict` and `/api/teams`.
*   **Frontend Dashboard (`templates/` & `static/`)**: A premium, cinematic, dark-themed responsive UI built using vanilla HTML5, CSS3, and JavaScript.

---

## 📂 Project Structure

```text
├── app.py                      # Flask Application Server
├── bball_ref_scraper.py        # Basketball Reference Data Scraper
├── test_predictor.py           # Command-line Matchup Simulator
├── check_tables.py             # Debugging utility for HTML tables
├── nba_advanced_predictor.pkl  # Trained XGBoost Model File
├── team_form.json              # Scraped & calculated team rolling stats
├── requirements.txt            # Python environment dependencies
├── ENGINE_DOCUMENTATION.md     # In-depth system documentation
├── static/                     # CSS stylesheets, JS logic, and images
└── templates/                  # HTML templates (index, game details, upcoming)
```
