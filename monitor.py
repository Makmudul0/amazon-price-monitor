import argparse
import csv
import html
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
OUT = BASE / "output"


def load_products():
    with open(BASE / "products.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_demo():
    with open(BASE / "demo_data.json", encoding="utf-8") as f:
        return json.load(f)


def read_price(product):
    price = product.get("price") or {}
    if isinstance(price, dict):
        value = price.get("value") or price.get("amount") or price.get("display")
    else:
        value = price
    if value is None:
        return None
    text = str(value).replace("$", "").replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return None


def fetch_canopy(asin, domain, api_key):
    query = urllib.parse.urlencode({"asin": asin, "domain": domain})
    url = "https://rest.canopyapi.co/api/amazon/product?" + query
    req = urllib.request.Request(url, headers={"API-KEY": api_key})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.loads(res.read().decode("utf-8"))
    product = data.get("data", {}).get("amazonProduct") or data.get("amazonProduct") or data
    return {
        "price": read_price(product),
        "rating": product.get("rating") or "",
        "stock": "in stock" if product.get("inStock") else "check listing",
        "seller": product.get("buyBoxSeller") or product.get("seller") or "",
    }


def build_rows(products, previous, current):
    rows = []
    alerts = []
    for item in products:
        asin = item["asin"]
        old = previous.get(asin, {})
        new = current.get(asin, {})
        old_price = old.get("price")
        new_price = new.get("price")
        my_price = float(item["my_price"])
        target = float(item["target_price"])
        change = None
        change_pct = None
        status = "no change"
        if old_price is not None and new_price is not None:
            change = round(new_price - old_price, 2)
            change_pct = round(change / old_price * 100, 1) if old_price else 0
            if change < 0:
                status = "price dropped"
            elif change > 0:
                status = "price increased"
        if new.get("stock") == "out of stock":
            status = "out of stock"
        row = {
            "asin": asin,
            "name": item["name"],
            "my_price": my_price,
            "old_price": old_price,
            "new_price": new_price,
            "change": change,
            "change_pct": change_pct,
            "rating": new.get("rating", ""),
            "stock": new.get("stock", ""),
            "seller": new.get("seller", ""),
            "status": status,
        }
        rows.append(row)
        if new_price is not None and new_price < my_price:
            alerts.append(
                f"{item['name']} is now ${new_price:.2f}. Your price is ${my_price:.2f}."
            )
        if new_price is not None and new_price <= target:
            alerts.append(f"{item['name']} reached your target price ${target:.2f}.")
        if new.get("stock") == "out of stock":
            alerts.append(f"{item['name']} is out of stock. This may be a chance to raise price or push ads.")
    return rows, alerts


def money(value):
    return "-" if value is None else f"${value:.2f}"


def save_csv(rows):
    OUT.mkdir(exist_ok=True)
    path = OUT / "report.csv"
    fields = ["asin", "name", "my_price", "old_price", "new_price", "change", "change_pct", "rating", "stock", "seller", "status"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return path


def save_alerts(alerts, demo):
    path = OUT / "alerts.txt"
    title = "DEMO ALERTS" if demo else "PRICE ALERTS"
    lines = [title, ""]
    lines += [f"- {a}" for a in alerts] or ["No alert today."]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def save_dashboard(rows, alerts, demo):
    dropped = sum(1 for r in rows if r["status"] == "price dropped")
    below = sum(1 for r in rows if r["new_price"] is not None and r["new_price"] < r["my_price"])
    out_stock = sum(1 for r in rows if r["stock"] == "out of stock")
    body_rows = ""
    for r in rows:
        cls = "drop" if r["status"] == "price dropped" else "up" if r["status"] == "price increased" else ""
        change = "-" if r["change"] is None else f"{r['change']:+.2f} ({r['change_pct']:+.1f}%)"
        body_rows += (
            f"<tr><td><b>{html.escape(r['name'])}</b><small>{r['asin']}</small></td>"
            f"<td>{money(r['my_price'])}</td><td>{money(r['old_price'])}</td>"
            f"<td><b>{money(r['new_price'])}</b></td><td class='{cls}'>{change}</td>"
            f"<td>{r['rating']}</td><td>{html.escape(str(r['stock']))}</td>"
            f"<td><span class='pill {cls}'>{html.escape(r['status'])}</span></td></tr>"
        )
    alert_items = "".join(f"<li>{html.escape(a)}</li>" for a in alerts) or "<li>No alert today.</li>"
    label = "Demo data only. Not live Amazon prices." if demo else "Live API data"
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Amazon Competitor Price Monitor Demo</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:Arial,sans-serif;background:#f4f6f8;color:#17202a}}
.wrap{{max-width:1120px;margin:0 auto;padding:28px 18px 44px}}h1{{margin:0 0 6px;font-size:32px}}
.sub{{color:#5d6d7e;margin-bottom:18px}}.badge{{display:inline-block;background:#fff3cd;border:1px solid #e6c65c;padding:6px 10px;border-radius:999px;font-size:13px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;margin:20px 0}}
.card{{background:white;border-radius:14px;padding:18px;box-shadow:0 2px 10px rgba(0,0,0,.06)}}.num{{font-size:34px;font-weight:bold}}
table{{width:100%;border-collapse:collapse;background:white;border-radius:14px;overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,.06)}}
th,td{{padding:13px;text-align:left;border-bottom:1px solid #edf0f2}}th{{background:#17202a;color:white}}small{{display:block;color:#7a8794;margin-top:3px}}
.drop{{color:#087f3f;font-weight:bold}}.up{{color:#b42318;font-weight:bold}}.pill{{background:#eef2f5;padding:5px 8px;border-radius:999px;font-size:13px}}
.alerts{{background:white;border-radius:14px;padding:18px;margin-top:18px;box-shadow:0 2px 10px rgba(0,0,0,.06)}}
@media(max-width:760px){{table{{font-size:13px}}th,td{{padding:9px}}}}
</style></head><body><div class="wrap">
<h1>Amazon Competitor Price Monitor</h1>
<div class="sub">Price change, stock change and target price alerts in one clean report.</div>
<span class="badge">{label}</span>
<div class="cards">
<div class="card"><div class="num">{len(rows)}</div>Products tracked</div>
<div class="card"><div class="num">{dropped}</div>Price drops</div>
<div class="card"><div class="num">{below}</div>Below your price</div>
<div class="card"><div class="num">{out_stock}</div>Out of stock</div>
</div>
<table><thead><tr><th>Product</th><th>Your price</th><th>Old price</th><th>New price</th><th>Change</th><th>Rating</th><th>Stock</th><th>Status</th></tr></thead>
<tbody>{body_rows}</tbody></table>
<div class="alerts"><h2>Alerts</h2><ul>{alert_items}</ul></div>
<p class="sub">Generated {datetime.now().strftime('%d %b %Y, %I:%M %p')}</p>
</div></body></html>"""
    path = OUT / "dashboard.html"
    path.write_text(page, encoding="utf-8")
    return path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="use Canopy API key from CANOPY_API_KEY")
    parser.add_argument("--domain", default="US")
    args = parser.parse_args()
    products = load_products()
    if args.live:
        api_key = os.environ.get("CANOPY_API_KEY")
        if not api_key:
            raise SystemExit("Set CANOPY_API_KEY first.")
        state_path = OUT / "state.json"
        previous = json.loads(state_path.read_text()) if state_path.exists() else {}
        current = {}
        for item in products:
            print("checking", item["asin"])
            current[item["asin"]] = fetch_canopy(item["asin"], args.domain, api_key)
        OUT.mkdir(exist_ok=True)
        state_path.write_text(json.dumps(current, indent=2), encoding="utf-8")
        demo = False
    else:
        data = load_demo()
        previous = data["previous"]
        current = data["current"]
        demo = True
    rows, alerts = build_rows(products, previous, current)
    print("report:", save_csv(rows))
    print("alerts:", save_alerts(alerts, demo))
    print("dashboard:", save_dashboard(rows, alerts, demo))
    print(f"done: {len(rows)} products, {len(alerts)} alerts")


if __name__ == "__main__":
    main()
