# Zippto Night Owl (India AI Open, Round 2)
Are late-night orders making money? No: Rs -21.52 per night order. See report.pdf (CFO memo on page 1).

- clean.sql, questions.sql: cleaning and the 12 answers
- build.py: runs the SQL (SQLite) and writes data/
- analysis.py: economics, experiment, forecast
- app.py: Streamlit dashboard

Run: unzip the dataset into raw/, then `pip install pandas numpy scipy`, `python build.py raw`, `python analysis.py raw`.
