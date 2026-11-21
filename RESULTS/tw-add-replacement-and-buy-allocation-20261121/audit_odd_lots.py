"""Audit saved ADD odd-lot tickets against dated official session observations."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

import numpy as np
import pandas as pd


OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
CANDIDATES = ROOT / "DATA/local/tw-b0-return-verification-and-improvement-20261121"
PREVIOUS = ROOT / "RESULTS/tw-b0-return-verification-and-improvement-20261121"
ODD_STUDY = "tw-193-oddlot-market-fill-integration-20261115"
MARKET_ARCHIVE = ROOT / "DATA/local" / ODD_STUDY
MARKET_MANIFEST = ROOT / "RESULTS" / ODD_STUDY / "market_source_receipts.json"
BENCHMARK_PATH = ROOT / "RESULTS/tw-193-longrun-robustness-alpha-20261117/account_identities.json"
OUTPUT = OUT / "ODD_LOT_AUDIT.json"
IDENTITY = {
    PREVIOUS / "CANDIDATE_AUDIT.json": "8efacd1461e4c58a4a0e5f85cabb76310c7cd93f4e69e14bef348c249080b79a",
    BENCHMARK_PATH: "06ad9cdd0d715570aff61f7bdce85ded37991d8c4177b94deb506b2ab85a15f8",
    MARKET_MANIFEST: "965c3995312af8c349321b258138427e2b57b0b00a526a9279739081b57ee291",
}
ADD_COMPLETE = {
    "001": "f3fab5b91b1d2deb86d72ee594c9c03298d57121b888f8bdaf9476ea8546f182",
    "011": "4257a36611b8bf074d39a0ccbcc55af4c1ff7db7b876b94996b8485bf39aa023",
    "111": "b4fac034d407e2719658fae78d565285788d9af443c2e437b8884686c3f7bd68",
}
EXCHANGE_SOURCES = {
    "6472": "https://www.tpex.org.tw/storage/eb_data/11212/11203028681.html",
    "8454": "https://www.twse.com.tw/company/newlisting?response=html&yy=",
    "8478": "https://www.twse.com.tw/rwd/staticFiles/product/publication/0002000155.pdf",
    "3406": "https://www.twse.com.tw/downloads/zh/about/company/annual_94.pdf",
}
FINAL_PRICE = {
    "ODD_INTRADAY": {"TWSE": (2, 6, 7, 8), "TPEX": (7, 2, 5, 6)},
    "ODD_AFTERHOURS": {"TWSE": (2, 5, 5, 5), "TPEX": (2, 5, 5, 5)},
}


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify(path, sha):
    assert digest(path) == sha, path
    return sha


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def csv(path):
    return pd.read_csv(path, dtype={"code": str}, float_precision="round_trip")


def archive_accounts():
    receipt = read_json(PREVIOUS / "CANDIDATE_AUDIT.json")["accounts"]
    benchmarks = read_json(BENCHMARK_PATH)
    accounts, evidence = {}, {}
    for profile in ADD_COMPLETE:
        name = "ADD_" + profile
        add = CANDIDATES / (name + "_full")
        manifest = read_json(add / "COMPLETE.json")
        verified = read_json(add / "VERIFIED.json")
        assert manifest["fingerprint"]["profile"] == profile and manifest["fingerprint"]["holdout_2026"] == "SEALED"
        evidence[name] = dict(folder=add.relative_to(ROOT).as_posix(),
                              complete_sha256=verify(add / "COMPLETE.json", ADD_COMPLETE[profile]),
                              verified_sha256=verify(add / "VERIFIED.json", receipt[name]["receipt_sha256"]),
                              verified_files={f: verify(add / f, pin) for f, pin in verified["files"].items()})
        comparison = benchmarks["0050_" + profile]
        base = ROOT / comparison["path"]
        evidence["0050_" + profile] = dict(folder=comparison["path"],
            verified_files={f: verify(base / f, pin) for f, pin in comparison["files"].items()},
            result_sha256=verify(base / "result.pkl", comparison["result_sha256"]))
        execution = read_json(base / "EXECUTION.json")
        assert execution["execution_profile"] == profile
        assert execution["profile_parameters"] == manifest["fingerprint"]["profile_parameters"]
        assert execution["sources"] == manifest["fingerprint"]["sources"]
        for key, folder in ((name, add), ("0050_" + profile, base)):
            d = csv(folder / "daily_account.csv")
            assert len(d) == 2194 and d.date.is_unique and d.date.is_monotonic_increasing
            assert d.date.iloc[0] == "2017-01-03" and d.date.iloc[-1] == "2025-12-31"
            accounts[key] = d
    return accounts, evidence


def submitted_tickets(key, path, daily):
    orders, fills, holdings = [csv(path / f"{name}.csv.gz") for name in ("orders", "fills", "holdings")]
    join = ["date", "ticket_id"]
    assert not orders.duplicated(join).any() and not fills.duplicated(join).any()
    assert not holdings.duplicated(["date", "code"]).any()
    assert orders.date.isin(daily.date).all() and holdings.date.isin(daily.date).all()
    prior = pd.Series(daily.date.shift(1).to_numpy(), index=daily.date)
    assert orders.signal_date.eq(orders.date.map(prior)).all()
    traded = orders[orders.status.isin(["FILLED", "PARTIAL"])]
    fields = ["code", "side", "venue", "quantity", "limit_price", "signal_date", "settlement_date"]
    pd.testing.assert_frame_equal(traded.set_index(join)[fields].sort_index(),
                                  fills.set_index(join)[fields].sort_index(), check_dtype=False)
    assert np.allclose(fills.notional, fills.quantity*fills.price, atol=1e-8, rtol=0)
    commission = np.maximum(np.where(fills.venue.eq("BOARD"), 20., 1.), fills.notional*.001425)
    tax = np.where(fills.side.eq("SELL"), np.where(fills.code.eq("0050"), .001, .003), 0.)
    assert np.allclose(fills.fee, commission+tax*fills.notional, atol=1e-8, rtol=0)
    positions = holdings.groupby("date").value.sum().reindex(daily.date, fill_value=0.)
    assert np.allclose(daily.nav, daily.cash+positions.to_numpy(), atol=1e-5, rtol=0)
    odd = orders[orders.venue.ne("BOARD")].copy()
    odd["requested_quantity"] = odd.submitted_quantity.fillna(odd.quantity)
    assert odd.requested_quantity.between(1, 999).all() and odd.requested_quantity.mod(1).eq(0).all()
    odd = odd.merge(fills[join+["price", "fee", "notional", "event_time", "price_source"]],
                    on=join, how="left", validate="one_to_one")
    assert np.where(odd.side.eq("BUY"), odd.price <= odd.limit_price+1e-8,
                    odd.price >= odd.limit_price-1e-8)[odd.price.notna()].all()
    before = pd.MultiIndex.from_arrays([odd.signal_date, odd.code])
    after = pd.MultiIndex.from_arrays([odd.date, odd.code])
    qty = holdings.set_index(["date", "code"]).quantity
    odd["preopen_model_units"] = qty.reindex(before, fill_value=0.).to_numpy()
    odd["close_model_units"] = qty.reindex(after, fill_value=0.).to_numpy()
    odd["account"] = key
    odd["year"] = odd.date.str[:4]
    odd["model_qty"] = odd.quantity.where(odd.price.notna(), 0.)
    odd["filled"] = odd.price.notna()
    odd["intent_twd"] = odd.requested_quantity*odd.limit_price
    keep = ["account", "year", "date", "code", "side", "venue", "ticket_id", "signal_date",
            "settlement_date", "status", "requested_quantity", "model_qty", "limit_price",
            "intent_twd", "price", "fee", "notional", "event_time", "price_source",
            "preopen_model_units", "close_model_units", "filled"]
    return odd[keep]


def historical_exchange(code, day):
    if code == "6472" and day >= "2017-04-19":
        return "TPEX" if day < "2023-12-19" else "TWSE"
    return "TWSE" if code in ("0050", "3406", "8454", "8478") else "UNKNOWN"


def number(cell):
    try:
        v = float(str(cell).replace(",", ""))
        return v if math.isfinite(v) else None
    except ValueError:
        return None


def rows_from_report(raw, market, day, venue, codes):
    report = json.loads(raw)
    compact = day.replace("-", "")
    roc = str(int(compact[:4])-1911)+compact[4:]
    assert str(report["date"]).replace("/", "").replace("-", "") in (compact, roc)
    assert str(report["stat"]).upper() == "OK"
    table = report.get("tables", [report])[0]
    title = str(table.get("title", report.get("title", "")))
    assert ("盤中零股" if venue == "ODD_INTRADAY" else "盤後零股") in title
    columns = table["fields"]
    vol, last, high, low = FINAL_PRICE[venue][market]
    assert "成交股數" in columns[vol]
    assert "成交價" in columns[last]
    if venue == "ODD_INTRADAY":
        assert "最高" in columns[high] and "最低" in columns[low]
    quotes = []
    for r in table["data"]:
        code = str(r[0]).strip()
        if code not in codes:
            continue
        volume, p, hi, lo = (number(r[i]) for i in (vol, last, high, low))
        if volume == 0:
            status = "NO_MARKET_TRADE"
        elif volume and min(x or 0 for x in (p, hi, lo)) > 0 and lo <= p <= hi:
            status = "QUOTE_AVAILABLE"
        else:
            status = "SOURCE_VALUE_UNKNOWN"
        quotes.append(dict(code=code, volume=volume, last=p, high=hi, low=lo, status=status))
    assert len({q["code"] for q in quotes}) == len(quotes)
    return dict(title=title, table_rows=len(table["data"]), quotes=quotes)


def venue_from_url(url):
    path = urlsplit(url).path.lower()
    return "ODD_INTRADAY" if path.endswith(("oddquote", "twtc7u")) else "ODD_AFTERHOURS"


def inputs_by_date(orders):
    return {key: set(group.code) for key, group in orders.groupby(["date", "venue"])}


def local_reports(orders):
    dates = inputs_by_date(orders)
    reports = []
    validated = 0
    for r in read_json(MARKET_MANIFEST):
        path = MARKET_ARCHIVE / r["file"]
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == r["sha256"], path
        validated += 1
        code = r["date"]
        day = f"{code[:4]}-{code[4:6]}-{code[6:]}"
        venue = venue_from_url(r["url"])
        if (day, venue) in dates:
            result = rows_from_report(raw, r["market"], day, venue, dates[day, venue])
            reports.append(dict(exchange=r["market"], date=day, venue=venue, url=r["url"],
                                sha256=r["sha256"], file=path.relative_to(ROOT).as_posix(), **result))
    return reports, validated


def largest_odd_fills(orders):
    result = []
    for year, n in (("2023", 6), ("2019", 2)):
        subset = orders[orders.account.eq("ADD_011") & orders.year.eq(year) & orders.filled]
        for side, group in subset.groupby("side"):
            result.extend(group.nlargest(n, "notional").index)
    return set(result)


def official_url(exchange, day, venue):
    if exchange == "TWSE":
        report = "TWTC7U" if venue == "ODD_INTRADAY" else "TWT53U"
        query = urlencode(dict(response="json", date=day.replace("-", ""), selectType="ALL"))
        return f"https://www.twse.com.tw/exchangeReport/{report}?{query}"
    report = "oddQuote" if venue == "ODD_INTRADAY" else "odd"
    query = urlencode(dict(date=day.replace("-", "/"), type="Daily", response="json"))
    return f"https://www.tpex.org.tw/www/zh-tw/afterTrading/{report}?{query}"


def collect(orders, pivotal, archives, previous):
    by_date = inputs_by_date(orders)
    covered = {(r["exchange"], r["date"], r["venue"]) for r in archives+previous}
    keys = set()
    for row in orders.loc[sorted(pivotal)].itertuples(index=False):
        exchange = historical_exchange(row.code, row.date)
        assert exchange != "UNKNOWN"
        keys.add((exchange, row.date, row.venue))
    reports = list(previous)
    stopped = {r["exchange"] for r in previous if r.get("http_status") in (401, 403, 429)}
    for exchange, day, venue in sorted(keys-covered, key=lambda k: (-int(k[1][:4]), k[1], k[0])):
        url = official_url(exchange, day, venue)
        rec = dict(exchange=exchange, date=day, venue=venue, url=url,
                   considered_utc=datetime.now(timezone.utc).isoformat())
        reports.append(rec)
        if exchange in stopped:
            rec["status"] = "NOT_REQUESTED_AFTER_ACCESS_REFUSAL"
            continue
        try:
            with urlopen(url, timeout=10) as response:
                assert urlsplit(response.geturl()).hostname == urlsplit(url).hostname
                raw = response.read(1_500_001)
                rec.update(http_status=response.status, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
                assert len(raw) <= 1_500_000
            rec.update(rows_from_report(raw, exchange, day, venue, by_date[day, venue]))
            rec["status"] = "OK"
            rec["retrieved_utc"] = datetime.now(timezone.utc).isoformat()
        except HTTPError as error:
            rec.update(status="HTTP_ERROR", http_status=error.code)
            if error.code in (401, 403, 429):
                stopped.add(exchange)
        except (OSError, ValueError, AssertionError, KeyError, IndexError) as error:
            rec.update(status="SOURCE_UNVERIFIED", error=type(error).__name__)
        print(exchange, day, venue, rec["status"], len(rec.get("quotes", [])), flush=True)
        time.sleep(.25)
    return reports



def price_net(side, quantity, price, code):
    gross = quantity*price
    commission = np.maximum(1., gross*.001425)
    tax_rate = np.where(np.asarray(code) == "0050", .001, .003)
    return np.where(np.asarray(side) == "BUY", -gross-commission, gross-commission-gross*tax_rate)


def compare_quotes(orders, reports, pivotal):
    by_key = defaultdict(list)
    snapshots = defaultdict(list)
    for receipt in reports:
        date, venue, exchange = (receipt[k] for k in ("date", "venue", "exchange"))
        snapshots[date, venue].append((exchange, receipt.get("status", "OK")))
        for quote in receipt.get("quotes", []):
            by_key[date, venue, quote["code"]].append(dict(
                exchange=exchange, source_url=receipt["url"], source_sha256=receipt["sha256"],
                source_kind="archive" if "file" in receipt else "targeted_public",
                **{f"market_{k}": v for k, v in quote.items() if k != "code"}))
    evidence = []
    for i, row in enumerate(orders.itertuples(index=False)):
        possible = by_key.get((row.date, row.venue, row.code), [])
        expected = historical_exchange(row.code, row.date)
        if expected != "UNKNOWN":
            possible = [r for r in possible if r["exchange"] == expected]
        summary = dict(expected_exchange=expected, pivotal_by_gross_notional=i in pivotal,
                       official_snapshots=json.dumps(snapshots.get((row.date, row.venue), [])),
                       actual_fill="UNKNOWN", synthetic_unit_to_share="UNKNOWN",
                       compatible_quantity_at_limit="UNKNOWN",
                       effective_venue_clock="SESSION_LEVEL_NO_QUEUE_OR_TICKET_TIMESTAMP")
        if len(possible) == 1:
            summary.update(possible[0])
        elif len(possible) > 1:
            summary.update(market_status="AMBIGUOUS_MARKET")
        else:
            summary.update(market_status="UNKNOWN_NO_EXACT_OFFICIAL_ROW")
        evidence.append(summary)
    data = pd.concat([orders, pd.DataFrame(evidence)], axis=1)
    quote = data.market_status.eq("QUOTE_AVAILABLE")
    known = quote | data.market_status.eq("NO_MARKET_TRADE")
    buy = data.side.eq("BUY")
    data["market_last_compatible"] = pd.Series(np.where(
        buy, data.market_last <= data.limit_price, data.market_last >= data.limit_price),
        dtype="boolean").where(quote)
    data["market_range_can_touch_limit"] = pd.Series(np.where(
        buy, data.market_low <= data.limit_price, data.market_high >= data.limit_price),
        dtype="boolean").where(quote)
    data["model_price_within_odd_range"] = pd.Series(
        (data.market_low <= data.price)&(data.price <= data.market_high), dtype="boolean"
    ).where(quote & data.filled)
    data["hypothetical_5pct_market_shares"] = np.floor(data.market_volume*.05).where(known)
    data["modeled_share_equivalent_assumption"] = "ONE_UNIT_EQUALS_ONE_SHARE_FOR_CAP_DIAGNOSTIC_ONLY"
    keys = ["account", "date", "code", "venue"]
    data["model_group_filled_units"] = data.groupby(keys).model_qty.transform("sum")
    data["market_full_volume_covers_group"] = pd.Series(
        data.market_volume >= data.model_group_filled_units, dtype="boolean").where(known & data.filled)
    data["market_5pct_covers_group"] = pd.Series(
        data.hypothetical_5pct_market_shares >= data.model_group_filled_units,
        dtype="boolean").where(known & data.filled)
    source_compatible = quote & data.filled & data.market_last_compatible.fillna(False)
    repriced = price_net(data.side, data.model_qty, data.market_last, data.code)
    original = np.where(buy, -data.notional-data.fee, data.notional-data.fee)
    data["last_price_fixed_size_net_delta_twd"] = np.where(source_compatible, repriced-original, np.nan)
    return data


def scope_totals(data):
    result = {}
    for label, rows in {
        "all": data, "BUY": data[data.side.eq("BUY")], "SELL": data[data.side.eq("SELL")],
        "pivotal": data[data.pivotal_by_gross_notional],
    }.items():
        fills = rows[rows.filled]
        status = rows.market_status.value_counts().to_dict()
        matched = rows.market_status.isin(["QUOTE_AVAILABLE", "NO_MARKET_TRADE"])
        covered = rows[matched & rows.filled]
        quoted_fills = fills[fills.market_status.eq("QUOTE_AVAILABLE")]
        result[label] = dict(orders=len(rows), fills=len(fills), order_source_status=status,
            known_orders=int(matched.sum()), known_fills=len(covered), unknown_fills=len(fills)-len(covered),
            filled_gross_twd=float(fills.notional.sum()), covered_filled_gross_twd=float(covered.notional.sum()),
            intent_gross_twd=float(rows.intent_twd.sum()), covered_intent_gross_twd=float(rows.loc[matched,"intent_twd"].sum()),
            model_price_outside_range=int(quoted_fills.model_price_within_odd_range.eq(False).sum()),
            quoted_fills_limit_range_excluded=int(quoted_fills.market_range_can_touch_limit.eq(False).sum()),
            quoted_fills_last_price_excluded=int(quoted_fills.market_last_compatible.eq(False).sum()),
            filled_rows_full_market_volume_short=int(covered.market_full_volume_covers_group.eq(False).sum()),
            filled_rows_5pct_short=int(covered.market_5pct_covers_group.eq(False).sum()))
    return result


def annual_returns(accounts):
    result = {}
    for profile in ADD_COMPLETE:
        add, ref = (accounts[key + "_" + profile] for key in ("ADD", "0050"))
        a = add.groupby(add.date.str[:4]).nav.last()
        b = ref.groupby(ref.date.str[:4]).nav.last()
        a0 = a.shift(1, fill_value=1e6)
        b0 = b.shift(1, fill_value=1e6)
        ar, br = a/a0-1, b/b0-1
        result[profile] = {y: dict(add_start_nav=float(a0[y]), add_end_nav=float(a[y]),
            add_return=float(ar[y]), benchmark_start_nav=float(b0[y]), benchmark_end_nav=float(b[y]),
            benchmark_return=float(br[y]), excess_pp=float(100*(ar[y]-br[y])),
            add_end_nav_margin_twd=float(a[y]-a0[y]*(1+br[y]))) for y in a.index}
    return result


def stress_math(year, rows, annual):
    result = annual["011"][year]
    start = result["add_start_nav"]
    margin = result["add_end_nav_margin_twd"]
    modeled_fills = rows[rows.filled]
    price = modeled_fills.price.to_numpy()
    delta_sign = np.where(modeled_fills.side.eq("BUY"), 1., -1.)
    q = modeled_fills.model_qty
    net = price_net(modeled_fills.side, q, price, modeled_fills.code)
    all_gross = float(modeled_fills.notional.sum())

    def delta(bps):
        stressed = price*(1+delta_sign*bps/10000.)
        return float(np.sum(price_net(modeled_fills.side, q, stressed, modeled_fills.code)-net))

    threshold = None
    if margin > 0 and all_gross and delta(10000.) < -margin:
        low, high = 0., 10000.
        for _ in range(50):
            middle = (low+high)/2.
            if delta(middle) < -margin:
                high = middle
            else:
                low = middle
        threshold = (low+high)/2.
    compatible = modeled_fills[modeled_fills.last_price_fixed_size_net_delta_twd.notna()]
    at5 = compatible[compatible.market_5pct_covers_group.fillna(False)]
    return dict(fixed_path_break_even_additional_adverse_bps=threshold, gross_odd_fills_twd=all_gross,
        saved_market_last_repricing=dict(eligible_fills=len(compatible),
            net_delta_twd=float(compatible.last_price_fixed_size_net_delta_twd.sum()),
            adjusted_margin_pp=100*(margin+compatible.last_price_fixed_size_net_delta_twd.sum())/start,
            eligible_at_5pct=len(at5), net_delta_at_5pct_twd=float(at5.last_price_fixed_size_net_delta_twd.sum())),
        uniform_adverse_price=[dict(bps=bps, net_delta_twd=delta(bps),
            resulting_excess_pp=100*(margin+delta(bps))/start) for bps in (10, 25, 50, 75, 100)],
        archived_001_excess_pp=annual["001"][year]["excess_pp"],
        archived_111_excess_pp=annual["111"][year]["excess_pp"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect-official", action="store_true",
        help="request only the predeclared pivotal date/session reports; default uses saved extracts")
    args = parser.parse_args()
    for path, value in IDENTITY.items():
        verify(path, value)
    accounts, audit_accounts = archive_accounts()
    scope = ["ADD_011", "0050_011"]
    odds = pd.concat([submitted_tickets(key, ROOT / audit_accounts[key]["folder"], accounts[key])
                      for key in scope], ignore_index=True)
    pivotal = largest_odd_fills(odds)
    archived, validated = local_reports(odds)
    if args.collect_official:
        saved = read_json(OUTPUT)["official_fresh_queries"] if OUTPUT.exists() else []
        benchmark_odd_tickets = set(odds.index[odds.account.eq("0050_011")])
        fresh = collect(odds, pivotal | benchmark_odd_tickets, archived, saved)
    else:
        fresh = read_json(OUTPUT)["official_fresh_queries"]
    evidence = compare_quotes(odds, archived+fresh, pivotal)
    archive_evidence = compare_quotes(odds, archived, pivotal)
    annual = annual_returns(accounts)
    funded = evidence[(evidence.account == "ADD_011") & (evidence.year == "2023")]
    assert len(funded[funded.filled]) == 455
    assert evidence.actual_fill.eq("UNKNOWN").all()
    exact = evidence.source_kind.notna()
    assert evidence.loc[exact, "source_sha256"].str.fullmatch(r"[0-9a-f]{64}").all()
    evidence_path = OUT / "ODD_LOT_EVIDENCE.csv"
    evidence.to_csv(evidence_path, index=False, lineterminator="\n")
    metrics = {k: {year: scope_totals(evidence[(evidence.account == k)&(evidence.year == year)])
                   for year in map(str, range(2017, 2026))} for k in scope}
    coverage = {k: scope_totals(evidence[evidence.account == k]) for k in scope}
    audit = dict(historical_window="2017-2025", holdout_2026="SEALED", actual_queue_fill="UNKNOWN",
        source_pins={k.relative_to(ROOT).as_posix(): v for k, v in IDENTITY.items()},
        account_archives=audit_accounts, inspected_official_archive_files=validated,
        selected_rule="ADD 2023 six largest filled odd tickets per side plus 2019 two per side by saved model notional, and all three 0050_011 odd entry orders",
        historical_exchange_primary_sources=EXCHANGE_SOURCES,
        official_fresh_queries=fresh, official_archive_only_coverage={
            k: scope_totals(archive_evidence[archive_evidence.account == k])
            for k in scope},
        coverage=coverage, by_year=metrics, annual_same_profile=annual,
        fixed_path_sensitivity={year: stress_math(year, evidence[
            (evidence.account == "ADD_011") & (evidence.year == year)], annual) for year in ("2019", "2023")},
        output_sha256={evidence_path.name: digest(evidence_path), "audit_odd_lots.py": digest(Path(__file__))})
    OUTPUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2, allow_nan=False)+"\n",
                      encoding="utf-8", newline="\n")
    print(json.dumps({"archive_files": validated, "fresh_received": sum(r["status"] == "OK" for r in fresh),
        "evidence_rows": len(evidence), "2023_coverage": metrics["ADD_011"]["2023"],
        "2023_stress": audit["fixed_path_sensitivity"]["2023"]}, ensure_ascii=True), flush=True)
    print("ODD_LOT_SOURCE_AND_LEDGER_CHECKS_PASS", flush=True)


if __name__ == "__main__":
    main()
