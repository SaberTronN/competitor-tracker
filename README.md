# Competitor tracker (private)
- `scripts/oilco_run.py` — run from repo root every 2 days: collects oilco.com.bd, compares with the last snapshot, saves `oilco/snapshots/<date>_raw.json.gz` and `oilco/history.json`, prints a JSON summary.
- `scripts/build_xlsx.py <raw.json.gz> <date> <out.xlsx>` — full product list spreadsheet.
- Oil House (oilhouse.com.bd) blocks non-Bangladesh servers, so it can't run in the cloud.
Sales are estimated from stock drops (restocks between runs hide some sales).
