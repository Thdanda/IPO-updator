"""Fetch Indian IPOs from NSE and BSE into data/ipos.json."""
import json, re, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
import requests

OUT = Path(__file__).parent / "data" / "ipos.json"
NOW = datetime.now(timezone(timedelta(hours=5, minutes=30)))
TODAY = NOW.date().isoformat()
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
NSE = "https://www.nseindia.com"
NSE_PAGE = NSE + "/market-data/all-upcoming-issues-ipo"
BSE = "https://api.bseindia.com/BseIndiaAPI/api/"

def date(v):
    for f in ("%d-%b-%Y", "%d %b %Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(re.sub(r"T\d.*", "", str(v).strip()), f).date().isoformat()
        except ValueError:
            pass
    return None

def price(v):
    n = re.findall(r"\d+(?:\.\d+)?", str(v or "").replace(",", "").replace("Rs.", ""))
    return "–".join(dict.fromkeys(n)) or None

def get(session, url, **kw):
    for attempt in range(3):
        try:
            r = session.get(url, timeout=30, **kw)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError):
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))

def nse():
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    s.get(NSE_PAGE, timeout=30)  # sets the cookies NSE requires
    s.headers.update({"Accept": "application/json", "Referer": NSE_PAGE})
    past = {"from_date": (NOW - timedelta(days=365)).strftime("%d-%m-%Y"),
            "to_date": NOW.strftime("%d-%m-%Y")}
    calls = [("/api/public-past-issues", past),
             ("/api/all-upcoming-issues", {"category": "ipo"}),
             ("/api/ipo-current-issue", None)]
    out = []
    for path, params in calls:
        for r in get(s, NSE + path, params=params) or []:
            kind = str(r.get("series") or r.get("securityType") or "").upper()
            out.append({
                "name": r.get("companyName") or r.get("company"),
                "board": "SME" if kind in ("SME", "SM", "ST") else "Mainboard" if kind in ("EQ", "BE", "EQUITY") else kind,
                "open": date(r.get("issueStartDate") or r.get("ipoStartDate")),
                "close": date(r.get("issueEndDate") or r.get("ipoEndDate")),
                "listed": date(r.get("listingDate")),
                "price": price(r.get("priceRange")) or price(r.get("issuePrice")),
                "exchange": "NSE"})
        time.sleep(2)
    return out

def bse():
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept": "application/json",
                      "Referer": "https://www.bseindia.com/"})
    data = get(s, BSE + "GetPublicIssue_par_updated/w", allow_redirects=False,
               params={"flag": 1, "status": "", "exchange": "", "ir_flag": "IPO"})
    return [{"name": r.get("Scrip_Name"),
             "board": "SME" if "sme" in str(r.get("eXCHANGE_PLATFORM")).lower() else "Mainboard",
             "open": date(r.get("Start_Dt")), "close": date(r.get("End_Dt")),
             "listed": None, "price": price(r.get("Price_Band")),
             "exchange": "BSE"} for r in data.get("Table") or []]

def key(r):
    name = re.sub(r"\b(limited|ltd)\b|[^a-z0-9]", "", r["name"].lower())
    return name, (r["open"] or "")[:7]

def status(r):
    if r["listed"] and r["listed"] <= TODAY:
        return "listed"
    if r["open"] and r["open"] > TODAY or not r["open"]:
        return "upcoming"
    if r["close"] and r["close"] >= TODAY:
        return "open"
    return "closed"

def main():
    old = json.loads(OUT.read_text()) if OUT.exists() else {"ipos": []}
    merged = {key(r): r for r in old["ipos"]}  # keeps history if a source fails
    sources = {}
    for label, fn in (("NSE", nse), ("BSE", bse)):
        try:
            rows = fn()
            for row in rows:
                if not row["name"]:
                    continue
                cur = merged.setdefault(key(row), row)
                cur.update({k: v for k, v in row.items() if v and k != "exchange"})
                if row["exchange"] not in cur["exchange"]:
                    cur["exchange"] += ", " + row["exchange"]
            sources[label] = "ok"
        except Exception as e:
            sources[label] = "failed"
            print(label, "failed:", e, file=sys.stderr)
    if "ok" not in sources.values():
        sys.exit("Both sources failed, keeping the old data.")
    ipos = [{**r, "status": status(r)} for r in merged.values()]
    ipos.sort(key=lambda r: r["open"] or "9999", reverse=True)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"updated": NOW.isoformat(timespec="minutes"),
                               "sources": sources, "ipos": ipos}, indent=1))
    print(len(ipos), "IPOs saved", sources)

if __name__ == "__main__":
    main()
