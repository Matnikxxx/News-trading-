"""Historical + upcoming release calendar for NFP, CPI and PPI from OFFICIAL BLS pages.

Sources (all public, no key):
  archive index : https://www.bls.gov/bls/news-release/{empsit|cpi|ppi}.htm
  archived text : https://www.bls.gov/news.release/archives/{id}_MMDDYYYY.htm  (release date in filename)
  latest text   : https://www.bls.gov/news.release/{id}.nr0.htm
  schedule      : https://www.bls.gov/schedule/news_release/{id}.htm           (upcoming dates + times)

The exact release timestamp is parsed from the embargo line inside each release
("embargoed until 8:30 a.m. (ET) Friday, January 5, 2024"). If that line is
missing the row is flagged time_source="assumed_0830" instead of silently assumed.
First-print headline figures are parsed from the same text, so values are exactly
what the market saw at release time (no later revisions => no look-ahead).
"""
from __future__ import annotations

import os
import re
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from collectors.http import Http, ProviderError, cached_get
from config.settings import ALLOWED_EVENTS, ECON, EVENTS, HISTORY_START, HTTP_USER_AGENT

ET = ZoneInfo("America/New_York")
BLS = "https://www.bls.gov"
MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september",
     "october", "november", "december"], 1)}
_http: Http | None = None


def http() -> Http:
    global _http
    if _http is None:
        # BLS refuses automated clients that do not identify themselves. Set NEWSAI_CONTACT (e.g. an email you
        # choose to share with BLS) to be identifiable; we never impersonate a browser.
        contact = os.environ.get("NEWSAI_CONTACT", "")
        _http = Http(min_interval=1.0, user_agent=HTTP_USER_AGENT + (f" ({contact})" if contact else ""))
    return _http


def _text(html: bytes) -> str:
    t = html.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&#160;", " ")
    return re.sub(r"\s+", " ", t)


# ---------- parsing (pure functions, unit-tested) ----------

EMBARGO = re.compile(
    r"embargoed until\s+(\d{1,2}):(\d{2})\s*([ap])\.?m\.?\s*\(?(?:ET|EDT|EST|Eastern)?\)?\s*,?\s*"
    r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)?,?\s*([a-z]+)\s+(\d{1,2}),?\s+(\d{4})", re.I)


def parse_embargo(text: str) -> datetime | None:
    m = EMBARGO.search(text)
    if not m:
        return None
    hh, mm, ap, mon, dd, yy = m.groups()
    h = int(hh) % 12 + (12 if ap.lower() == "p" else 0)
    if mon.lower() not in MONTHS:
        return None
    return datetime(int(yy), MONTHS[mon.lower()], int(dd), h, int(mm), tzinfo=ET)


_NUM = r"([0-9][0-9,]*(?:\.[0-9]+)?)"
_DOWN = ("declin", "fell", "decreas", "edged down", "lower", "down")


def _signed(verb: str, num: str) -> float:
    v = float(num.replace(",", ""))
    return -v if any(w in verb.lower() for w in _DOWN) else v


def parse_nfp(text: str) -> dict:
    out: dict = {}
    m = re.search(r"Total nonfarm payroll employment\s+([a-z ]+?)\s+(?:by\s+)?\(?([+-]?)" + _NUM, text, re.I)
    if m:
        verb, sign, num = m.groups()
        v = float(num.replace(",", ""))
        if sign == "-" or (not sign and any(w in verb.lower() for w in _DOWN)):
            v = -v
        if "million" in text[m.end():m.end() + 12].lower():
            v *= 1_000_000
        out["actual"] = v / 1000.0  # thousands of jobs
    elif re.search(r"Total nonfarm payroll employment (?:was )?(?:essentially )?unchanged", text, re.I):
        out["actual"] = 0.0
    m = re.search(r"unemployment rate\s+[a-z ,]*?(?:at|to|was)\s+" + _NUM + r"\s*percent", text, re.I)
    if m:
        out["unemployment_rate"] = float(m.group(1))
    m = re.search(r"average hourly earnings[^.]{0,200}?(rose|increased|declined|fell|decreased|edged up|edged down)"
                  r"[^.]{0,80}?" + _NUM + r"\s*percent", text, re.I)
    if m:
        out["avg_hourly_earnings_mom"] = _signed(m.group(1), m.group(2))
    return out


def _pct_after(pattern: str, text: str) -> float | None:
    m = re.search(pattern + r"\s+(rose|increased|declined|fell|decreased|edged up|edged down|advanced|"
                  r"moved up|moved down|was unchanged|were unchanged|remained unchanged|unchanged)"
                  r"(?:\s+by)?\s*" + _NUM + r"?\s*(percent)?", text, re.I)
    if not m:
        return None
    verb, num, _ = m.groups()
    if "unchanged" in verb.lower():
        return 0.0
    return _signed(verb, num) if num else None


def parse_cpi(text: str) -> dict:
    out: dict = {}
    v = _pct_after(r"Consumer Price Index for All Urban Consumers \(CPI-U\)", text)
    if v is not None:
        out["actual"] = v
    v = _pct_after(r"index for all items less food and energy", text)
    if v is not None:
        out["core_mom"] = v
    m = re.search(r"all items index (?:rose|increased|declined|fell)\s+" + _NUM + r"\s*percent (?:for|over) the (?:last )?12 months", text, re.I)
    if m:
        out["yoy"] = float(m.group(1))
    return out


def parse_ppi(text: str) -> dict:
    out: dict = {}
    v = _pct_after(r"Producer Price Index for final demand", text)
    if v is not None:
        out["actual"] = v
    v = _pct_after(r"(?:index for )?final demand less foods, energy, and trade services", text)
    if v is not None:
        out["core_mom"] = v
    return out


PARSERS = {"NFP": parse_nfp, "CPI": parse_cpi, "PPI": parse_ppi}


def parse_reference_period(text: str, release: datetime) -> str:
    """Reference month (YYYY-MM) the release covers; derived from the text, falling back to release month - 1."""
    m = re.search(r"\b(?:in|for)\s+(January|February|March|April|May|June|July|August|September|October|"
                  r"November|December)\b", text)
    if m:
        mon = MONTHS[m.group(1).lower()]
        yr = release.year - (1 if mon > release.month else 0)
        return f"{yr}-{mon:02d}"
    p = (pd.Timestamp(release.date()) - pd.offsets.MonthBegin(1) - pd.offsets.MonthBegin(1))
    return p.strftime("%Y-%m")


# ---------- fetching ----------

def archive_links(event: str) -> list[tuple[str, datetime]]:
    bid = EVENTS[event]["bls_archive"]
    html = cached_get(http(), f"{BLS}/bls/news-release/{bid}.htm", "bls", refresh=True)
    out = []
    for m in re.finditer(rf"(/news\.release/archives/{bid}_(\d{{2}})(\d{{2}})(\d{{4}})\.htm)", html.decode("utf-8", "replace")):
        path, mm, dd, yy = m.groups()
        out.append((BLS + path, datetime(int(yy), int(mm), int(dd))))
    return sorted(set(out), key=lambda x: x[1])


def parse_release(event: str, url: str, html: bytes, fallback_date: datetime | None) -> dict:
    text = _text(html)
    ts = parse_embargo(text)
    src = "embargo_line"
    if ts is None:
        if fallback_date is None:
            raise ProviderError(f"{url}: no embargo line and no fallback date")
        ts, src = datetime(fallback_date.year, fallback_date.month, fallback_date.day, 8, 30, tzinfo=ET), "assumed_0830"
    row = {"event": event, "release_et": ts.isoformat(), "release_utc": ts.astimezone(ZoneInfo("UTC")).isoformat(),
           "reference_period": parse_reference_period(text, ts), "time_source": src, "source_url": url}
    row.update(PARSERS[event](text))
    return row


def collect_history(events=ALLOWED_EVENTS, start: str = HISTORY_START) -> pd.DataFrame:
    rows = []
    for ev in events:
        links = [(u, d) for u, d in archive_links(ev) if d >= datetime.fromisoformat(start)]
        for url, d in links:
            html = cached_get(http(), url, "bls")
            rows.append(parse_release(ev, url, html, d))
        cur = EVENTS[ev]["current_release"]
        html = cached_get(http(), cur, "bls", refresh=True)
        r = parse_release(ev, cur, html, None)
        if not any(x["release_et"] == r["release_et"] and x["event"] == ev for x in rows):
            rows.append(r)
    df = pd.DataFrame(rows).sort_values("release_utc").drop_duplicates(["event", "release_utc"]).reset_index(drop=True)
    df["event_id"] = df["event"] + "_" + df["release_et"].str[:10]
    return df


def parse_schedule(event: str, html: bytes) -> list[dict]:
    """Upcoming release rows from the BLS schedule page table."""
    text = _text(html)
    rows = []
    for m in re.finditer(r"([A-Z][a-z]+ \d{4})\s+([A-Z][a-z]{2})\.?\s+(\d{1,2}),\s+(\d{4})\s+(\d{1,2}):(\d{2})\s*([AP])M", text):
        ref, mon, dd, yy, hh, mi, ap = m.groups()
        mon_i = next((v for k, v in MONTHS.items() if k.startswith(mon.lower())), None)
        if not mon_i:
            continue
        h = int(hh) % 12 + (12 if ap == "P" else 0)
        ts = datetime(int(yy), mon_i, int(dd), h, int(mi), tzinfo=ET)
        rows.append({"event": event, "release_et": ts.isoformat(),
                     "release_utc": ts.astimezone(ZoneInfo("UTC")).isoformat(),
                     "reference_period": ref, "time_source": "bls_schedule", "source_url": EVENTS[event]["schedule_page"]})
    return rows


def collect_schedule(events=ALLOWED_EVENTS) -> pd.DataFrame:
    rows = []
    for ev in events:
        html = cached_get(http(), EVENTS[ev]["schedule_page"], "bls", refresh=True)
        rows += parse_schedule(ev, html)
    df = pd.DataFrame(rows)
    if len(df):
        df["event_id"] = df["event"] + "_" + df["release_et"].str[:10]
    return df


def load_events() -> pd.DataFrame:
    p = ECON / "events.csv"
    if not p.exists():
        raise FileNotFoundError("data/economic/events.csv missing: run `python main.py collect-calendar`")
    df = pd.read_csv(p)
    df = df[df["event"].isin(ALLOWED_EVENTS)]  # hard scope guard
    df["release_utc"] = pd.to_datetime(df["release_utc"], utc=True)
    return df.reset_index(drop=True)


def load_schedule() -> pd.DataFrame:
    p = ECON / "schedule.csv"
    if not p.exists():
        return pd.DataFrame(columns=["event", "event_id", "release_utc", "release_et", "reference_period"])
    df = pd.read_csv(p)
    df = df[df["event"].isin(ALLOWED_EVENTS)]
    df["release_utc"] = pd.to_datetime(df["release_utc"], utc=True)
    return df.reset_index(drop=True)


FRED_RELEASE_IDS = {"NFP": 50, "CPI": 10, "PPI": 46}


def schedule_from_fred() -> pd.DataFrame:
    """Upcoming official release dates from FRED's release calendar (includes future scheduled dates)."""
    from collectors import fred
    rows = []
    today = datetime.now(ET).date().isoformat()
    for ev, rid in FRED_RELEASE_IDS.items():
        j = fred._api("release/dates", release_id=rid, realtime_start=today, realtime_end="9999-12-31",
                      include_release_dates_with_no_data="true", sort_order="asc", limit=24)
        for d in j.get("release_dates", []):
            day = datetime.fromisoformat(d["date"])
            ts = datetime(day.year, day.month, day.day, 8, 30, tzinfo=ET)
            rows.append({"event": ev, "release_et": ts.isoformat(), "release_utc": ts.astimezone(ZoneInfo("UTC")).isoformat(),
                         "reference_period": "", "time_source": "bls_standard_0830", "source_url": f"FRED:release/{rid}"})
    df = pd.DataFrame(rows)
    if len(df):
        df["event_id"] = df["event"] + "_" + df["release_et"].str[:10]
    return df


def update(start: str = HISTORY_START) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Official BLS archive first; FRED/ALFRED if BLS refuses automated clients."""
    from collectors import fred
    ECON.mkdir(parents=True, exist_ok=True)
    try:
        hist = collect_history(start=start)
    except ProviderError as e:
        print(f"[calendar] BLS archive unavailable ({e}); using ALFRED first prints")
        hist = pd.concat([fred.first_prints(ev, start) for ev in ALLOWED_EVENTS], ignore_index=True)
        hist = hist.sort_values("release_utc").reset_index(drop=True)
        hist["event_id"] = hist["event"] + "_" + hist["release_et"].str[:10]
    if hist.empty:
        raise ProviderError("no calendar source returned data")
    hist.to_csv(ECON / "events.csv", index=False)
    sched = pd.DataFrame()
    for fn in (collect_schedule, schedule_from_fred):
        try:
            sched = fn()
            if len(sched):
                break
        except ProviderError as e:
            print(f"[calendar] schedule source failed: {e}")
    if len(sched):
        sched.to_csv(ECON / "schedule.csv", index=False)
    return hist, sched
