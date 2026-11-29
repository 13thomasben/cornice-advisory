"""
Momentum math for Carbon Arc tables.

Feed it the markdown table (or JSON rows) a Carbon Arc call returns; it groups by entity
(and any extra dimension columns), drops the trailing partial period, and computes
YoY growth, acceleration, share shift and a simple momentum score per series.

    python3 momentum.py --period quarter < table.md
    python3 momentum.py --period month --json rows.json
    python3 momentum.py --period quarter --keep-partial < table.md   # if you know the last bucket is complete
    python3 momentum.py --period quarter --sum-dims < table.md       # collapse Online/Physical rows into one series per entity

Stdlib only. Deterministic.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import date
from typing import Dict, List, Optional, Tuple

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def parse_markdown_table(text: str) -> List[dict]:
    rows: List[dict] = []
    header: Optional[List[str]] = None
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = [c.upper() for c in cells]
            continue
        if all(set(c) <= set(":-") for c in cells):
            continue
        if len(cells) != len(header):
            continue
        rows.append(dict(zip(header, cells)))
    return rows


def _num(s: str) -> Optional[float]:
    try:
        return float(str(s).replace(",", ""))
    except ValueError:
        return None


def series_from_rows(rows: List[dict], sum_dims: bool = False) -> Tuple[Dict[tuple, Dict[str, float]], str, List[str]]:
    """Return {(entity, dim1, dim2...): {date: value}}, metric column name, dimension names.
    With sum_dims=True extra dimension columns are summed away, giving one series per entity."""
    if not rows:
        return {}, "", []
    cols = list(rows[0].keys())
    date_col = next((c for c in cols if c == "DATE"), None)
    metric_col = cols[-1]
    name_col = next((c for c in cols if c == "ENTITY NAME"), None)
    skip = {date_col, metric_col, name_col, "ENTITY REPRESENTATION", "ENTITY ID"}
    dims = [c for c in cols if c not in skip and c is not None]
    out: Dict[tuple, Dict[str, float]] = defaultdict(dict)
    for r in rows:
        v = _num(r.get(metric_col, ""))
        d = r.get(date_col, "") if date_col else ""
        if v is None or (date_col and not DATE_RE.match(d)):
            continue
        if sum_dims:
            key = (r.get(name_col, "*"),)
            out[key][d] = out[key].get(d, 0.0) + v
        else:
            key = (r.get(name_col, "*"),) + tuple(r.get(c, "") for c in dims)
            out[key][d] = v
    return out, metric_col, ([] if sum_dims else dims)


def _periods_back(period: str) -> int:
    return {"quarter": 4, "month": 12, "week": 52, "year": 1, "day": 365}[period]


def is_partial(last: str, period: str, today: Optional[date] = None) -> bool:
    """A bucket whose end date is in the future (relative to today) is partial."""
    today = today or date.today()
    y, m, d = (int(x) for x in last.split("-"))
    return date(y, m, d) > today


def analyze(series: Dict[tuple, Dict[str, float]], period: str, drop_partial: bool = True,
            today: Optional[date] = None) -> List[dict]:
    back = _periods_back(period)
    all_dates = sorted({d for s in series.values() for d in s})
    if not all_dates:
        return []
    last = all_dates[-1]
    dropped = None
    if drop_partial and is_partial(last, period, today):
        dropped = last
        all_dates = all_dates[:-1]
        last = all_dates[-1] if all_dates else None
    if last is None:
        return []
    # group totals for share math
    totals = {d: sum(s.get(d, 0.0) for s in series.values()) for d in all_dates}

    def g(s, i_now, i_prev):
        if i_now < 0 or i_prev < 0 or i_now >= len(all_dates) or i_prev >= len(all_dates):
            return None
        a, b = s.get(all_dates[i_now]), s.get(all_dates[i_prev])
        if a is None or b in (None, 0):
            return None
        return a / b - 1

    results = []
    i_last = len(all_dates) - 1
    for key, s in series.items():
        yoy = g(s, i_last, i_last - back)
        yoy_prev = g(s, i_last - back, i_last - 2 * back)
        accel = (yoy - yoy_prev) if (yoy is not None and yoy_prev is not None) else None
        seq = g(s, i_last, i_last - 1)
        share_now = s.get(last, 0.0) / totals[last] if totals[last] else None
        d_prev = all_dates[i_last - back] if i_last - back >= 0 else None
        share_prev = (s.get(d_prev, 0.0) / totals[d_prev]) if (d_prev and totals.get(d_prev)) else None
        share_shift = (share_now - share_prev) if (share_now is not None and share_prev is not None) else None
        # momentum score: yoy + 0.5*accel, clipped; None-safe
        score = None
        if yoy is not None:
            score = yoy + (0.5 * accel if accel is not None else 0.0)
        results.append({
            "entity": key[0], "dims": list(key[1:]),
            "last_complete_period": last, "dropped_partial_period": dropped,
            "level": s.get(last), "level_yago": s.get(d_prev) if d_prev else None,
            "yoy": yoy, "yoy_prev": yoy_prev, "accel": accel, "seq": seq,
            "share_now": share_now, "share_shift": share_shift, "score": score,
            "n_points": len(s),
        })
    results.sort(key=lambda r: (r["score"] is None, -(r["score"] or 0)))
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--period", choices=["day", "week", "month", "quarter", "year"], default="quarter")
    ap.add_argument("--json", help="JSON file of rows (list of dicts with DATE, ENTITY NAME, metric) instead of stdin markdown")
    ap.add_argument("--keep-partial", action="store_true")
    ap.add_argument("--sum-dims", action="store_true", help="sum across extra dimension columns (e.g. TRANSACTION METHOD)")
    ap.add_argument("--today", help="YYYY-MM-DD override for partial-period detection")
    ap.add_argument("--min-abs-yoy", type=float, default=0.0, help="only print rows with |yoy| >= this")
    a = ap.parse_args(argv)
    if a.json:
        with open(a.json) as fh:
            rows = json.load(fh)
    else:
        rows = parse_markdown_table(sys.stdin.read())
    series, metric, dims = series_from_rows(rows, sum_dims=a.sum_dims)
    today = date.fromisoformat(a.today) if a.today else None
    res = analyze(series, a.period, drop_partial=not a.keep_partial, today=today)
    res = [r for r in res if r["yoy"] is None or abs(r["yoy"]) >= a.min_abs_yoy]
    print(json.dumps({"metric": metric, "dims": dims, "n_series": len(series), "results": res}, indent=2))
    return 0


if __name__ == "__main__" and not (len(sys.argv) > 1 and sys.argv[1] == "rankings"):
    sys.exit(main())


# --------------------------------------------------------------------------- #
# Ranking-table join: several "Top N <entities> by <metric> during <period>" files
# --------------------------------------------------------------------------- #

def join_rankings(files_by_period: Dict[str, str]) -> List[dict]:
    """files_by_period: {"2024-09-30": path, "2025-09-30": path, "2026-09-30": path}.
    Each file is a markdown ranking table (ENTITY ID | ENTITY NAME | metric). Returns rows
    with level per period, yoy (latest vs previous), accel (yoy - yoy_prev), share_shift, rank moves."""
    periods = sorted(files_by_period)
    data: Dict[str, Dict[str, float]] = defaultdict(dict)   # entity -> period -> value
    ranks: Dict[str, Dict[str, int]] = defaultdict(dict)
    for per in periods:
        with open(files_by_period[per]) as fh:
            rows = parse_markdown_table(fh.read())
        if not rows:
            continue
        cols = list(rows[0].keys())
        name_col = "ENTITY NAME" if "ENTITY NAME" in cols else cols[1]
        metric_col = cols[-1]
        for i, r in enumerate(rows):
            v = _num(r.get(metric_col, ""))
            if v is None:
                continue
            data[r[name_col]][per] = v
            ranks[r[name_col]][per] = i + 1
    totals = {per: sum(d.get(per, 0.0) for d in data.values()) for per in periods}
    out = []
    last = periods[-1]
    prev = periods[-2] if len(periods) >= 2 else None
    prev2 = periods[-3] if len(periods) >= 3 else None
    for ent, d in data.items():
        yoy = (d[last] / d[prev] - 1) if (prev and last in d and d.get(prev)) else None
        yoy_prev = (d[prev] / d[prev2] - 1) if (prev2 and prev in d and d.get(prev2)) else None
        accel = (yoy - yoy_prev) if (yoy is not None and yoy_prev is not None) else None
        share_now = d[last] / totals[last] if (last in d and totals[last]) else None
        share_prev = d[prev] / totals[prev] if (prev and prev in d and totals.get(prev)) else None
        out.append({
            "entity": ent, "levels": {p: d.get(p) for p in periods}, "ranks": {p: ranks[ent].get(p) for p in periods},
            "in_all_periods": all(p in d for p in periods),
            "yoy": yoy, "yoy_prev": yoy_prev, "accel": accel,
            "share_now": share_now, "share_shift": (share_now - share_prev) if (share_now is not None and share_prev is not None) else None,
            "rank_move": (ranks[ent].get(prev) - ranks[ent].get(last)) if (prev and ranks[ent].get(prev) and ranks[ent].get(last)) else None,
            "score": (yoy + 0.5 * accel) if (yoy is not None and accel is not None) else yoy,
        })
    out.sort(key=lambda r: (r["score"] is None, -(r["score"] or 0)))
    return out


def _main_rankings(argv: List[str]) -> int:
    """python3 momentum.py rankings 2024-09-30=fileA.md 2025-09-30=fileB.md 2026-09-30=fileC.md"""
    files = {}
    for item in argv:
        per, path = item.split("=", 1)
        files[per] = path
    print(json.dumps({"periods": sorted(files), "results": join_rankings(files)}, indent=2))
    return 0


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "rankings":
    sys.exit(_main_rankings(sys.argv[2:]))
