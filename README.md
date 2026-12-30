# Amazon price monitor

Small Python tool to track competitor prices by ASIN.

It compares old and new prices, checks stock and makes a CSV report, an alert list and a simple dashboard page. Demo mode uses sample data. Live mode uses Canopy API, so no direct Amazon scraping is needed.

![Dashboard](output/dashboard.png)

## Run demo

```bash
python monitor.py
```

Open `output/dashboard.html` in a browser.

## Run with live data

Put real ASINs in `products.csv`. Keep the API key in an environment variable.

```bash
export CANOPY_API_KEY="your key"
python monitor.py --live --domain US
```

The first live run saves current prices in `output/state.json`. Later runs compare new prices with the saved run.

## Files

- `monitor.py` main script
- `products.csv` ASIN list with my price and target price
- `demo_data.json` sample data for demo mode
- `output/report.csv` sample report
- `output/alerts.txt` sample alerts
- `output/dashboard.html` sample dashboard
