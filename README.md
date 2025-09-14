# Loan Call Assistant

This project implements an agentic app using SQLite to store customer + call history data and answer natural language queries.

## Files
- `setup.py` – package setup
- `requirements.txt` – dependencies
- `models.py` – database schema
- `store_setup.py` – database setup
- `run_import.py` – import CSV into SQLite
- `businesslogic.py` – compute best phone/time logic
- `customer_process.py` – query processing
- `agent.py` – CLI entry
- `ui.py` – FastAPI interface

## Usage
1. Install deps: `pip install -r requirements.txt`
2. Import data: `python run_import.py --csv customer_call_history.csv`
3. Run API: `uvicorn ui:app --reload`
4. Query: `curl -X POST http://127.0.0.1:8000/query -H "Content-Type: application/json" -d '{"query":"Best phone # to call for Alice Johnson"}'`
