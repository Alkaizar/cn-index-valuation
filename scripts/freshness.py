"""Dates of the values shown in the report."""


def _last_date(rows, key="trade_date"):
    return max((str(row.get(key) or "") for row in rows), default="")


def source_dates(names, codes, etfs, raw, pcr, shares, etfraw, bond_date):
    rows = []
    for name in names:
        index = raw.get(codes[name]) or {}
        option = pcr.get(name) or {}
        rows.append({
            "name": name,
            "quote": _last_date(index.get("daily") or []),
            "valuation": _last_date(index.get("basic") or []),
            "pcr_oi": option.get("oi_date") or "",
            "pcr_volume": option.get("vol_date") or "",
            "shares": (shares.get(name) or {}).get("date") or "",
            "etf_quote": _last_date((etfraw.get("fdaily") or {}).get(etfs[name]) or []),
        })
    return {"indexes": rows, "bond": bond_date or ""}
