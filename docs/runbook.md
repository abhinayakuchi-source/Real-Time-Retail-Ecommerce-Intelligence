# Runbook (Windows, PowerShell)

## One-time setup
1. Install Python 3.11, PostgreSQL, Git.
2. `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1`
3. `python -m pip install -r requirements.txt`
4. Copy `.env.example` to `.env`, set the database password and `FX_API_BASE_URL`.
5. Create the database and user (see README).
6. Put the 11 Olist CSVs in `data\raw\`.
7. `python scripts/check_project_files.py` then `python -m pytest -v`

## Run everything
```powershell
python scripts/run_pipeline.py              # first run or refresh
python scripts/run_pipeline.py --from core  # resume after fixing a step
python scripts/run_pipeline.py --with-fx --with-excel
```

## Run the apps
```powershell
streamlit run streamlit_app/Executive_Summary.py
python scripts/run_simulator.py --batches 200 --interval 3   # second terminal
python scripts/export_excel.py
python scripts/powerbi_reference_values.py                   # compare with Power BI cards
```

## Troubleshooting
| Problem | Action |
|---|---|
| Missing or broken file | `python scripts/check_project_files.py` |
| `permission denied` or connection errors | `python scripts/test_db_connection.py` |
| A page says a table is missing | Run the script named in the message, or the pipeline `--from` that step |
| A reconciliation check is non-zero | Do not publish numbers; find the cause first (`docs/results_summary.md`) |
| Streamlit shows old numbers | Cached for 5 minutes; clear the cache from the app menu |