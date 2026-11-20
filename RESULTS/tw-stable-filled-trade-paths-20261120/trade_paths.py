"""Reconstruct the original C/011 spells and probe isolated next-session sales."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import gzip
import json

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
RESULTS = ROOT / "RESULTS"
LOCAL = ROOT / "DATA/local" / OUT.name
SLOTS = RESULTS / "tw-stable-slots-and-entry-longrun-20261120"
SLEEVE = RESULTS / "tw-stable-sleeve-architecture-20261119"
SAVED = ROOT / "DATA/local" / SLEEVE.name
WALLET = SAVED / "C_011_v2"
ARCHIVE = SAVED / "episode_audit/C_011/position_episodes.csv.gz"
EPS = 1e-10
FEE = .001425
TAX = .003
HORIZONS = (5, 10, 20)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_csv(directory, name, frame):
    text = frame.to_csv(index=False, lineterminator="\n", float_format="%.12g")
    path = directory / name
    if path.suffix == ".gz":
        with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as stream:
            stream.write(text.encode("utf-8"))
    else:
        path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path, item):
    path.write_text(json.dumps(item, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")


def read(path):
    return pd.read_csv(path, dtype={"code": str}, float_precision="round_trip")


def verify_source():
    baseline = json.loads((SLOTS / "ACCOUNT_AUDIT.json").read_bytes())
    complete = json.loads((WALLET / "COMPLETE.json").read_bytes())
    assert complete["fingerprint"]["profile_parameters"] == dict(send=.05, fill=.05, odd=True, slip=.001)
    assert baseline["inputs"]["C"]["result_sha256"] == complete["files"]["result.pkl"]
    assert digest(ARCHIVE) == baseline["inputs"]["C"]["episode_sha256"]
    for name, expected in complete["files"].items():
        assert digest(WALLET / name) == expected, name
    return baseline


def episode_snapshot(spell, session, mark, stale, original_exit=False):
    return dict(episode_id=spell["episode_id"], code=spell["code"], session=session,
                age=session-spell["start"], quantity=spell["quantity"], buy_cost=spell["buy_cost"],
                sell_proceeds=spell["sell_proceeds"], buy_tickets=spell["buy_tickets"],
                sell_tickets=spell["sell_tickets"], mark=mark, stale=stale,
                action_days=spell["action_days"], original_exit=original_exit)


def reconstruct(model):
    fills = read(WALLET / "fills.csv.gz")
    holdings = read(WALLET / "holdings.csv.gz")
    events = {date: group for date, group in fills.groupby("date", sort=False)}
    marks = {date: group.set_index("code") for date, group in holdings.groupby("date", sort=False)}
    active, spells, snapshots, last_end = {}, [], [], {}
    max_qty_error = 0.
    for session, date in enumerate(model.dates):
        for code, spell in active.items():
            ratio = model.panel["actions"][session, model.ci[code]]
            assert np.isfinite(ratio) and ratio > 0
            if abs(ratio-1.) > 1e-12:
                spell["quantity"] *= ratio
                spell["action_days"] += 1
        rows = events.get(date)
        if rows is not None:
            assert rows.event_time.diff().dropna().ge(-1e-9).all()
            for row in rows.itertuples(index=False):
                assert row.signal_date < row.date
                if row.side == "BUY":
                    if row.code not in active:
                        spell = dict(episode_id=len(spells)+1, code=row.code, start=session, end=-1,
                                     buy_signal=row.signal_date, quantity=0., buy_cost=0., sell_proceeds=0.,
                                     buy_commission=0., sell_commission=0., sell_tax=0., fixed_quote_slip=0.,
                                     buy_tickets=0, sell_tickets=0, action_days=0,
                                     same_day_reentry=last_end.get(row.code) == session)
                        spells.append(spell)
                        active[row.code] = spell
                    spell = active[row.code]
                    spell["quantity"] += row.quantity
                    spell["buy_cost"] += row.notional+row.fee
                    spell["buy_commission"] += row.fee
                    spell["buy_tickets"] += 1
                    spell["fixed_quote_slip"] += row.notional-row.notional/1.001
                else:
                    assert row.side == "SELL" and row.code in active
                    spell = active[row.code]
                    spell["quantity"] -= row.quantity
                    spell["sell_proceeds"] += row.notional-row.fee
                    spell["sell_tax"] += TAX*row.notional
                    spell["sell_commission"] += row.fee-TAX*row.notional
                    spell["sell_tickets"] += 1
                    spell["fixed_quote_slip"] += row.notional/.999-row.notional
                    assert spell["quantity"] >= -1e-6
                    if spell["quantity"] <= EPS:
                        spell["quantity"] = 0.
                        spell["end"] = session
                        last_end[row.code] = session
                        snapshots.append(episode_snapshot(spell, session, np.nan, False, True))
                        del active[row.code]
        daily = marks.get(date)
        assert set(active) == (set() if daily is None else set(daily.index)), date
        for code, spell in active.items():
            saved = daily.loc[code]
            error = abs(saved.quantity-spell["quantity"])
            max_qty_error = max(max_qty_error, float(error))
            assert error <= max(1e-5, abs(saved.quantity)*1e-10), (date, code, error)
            snapshots.append(episode_snapshot(spell, session, saved.mark, saved.stale_mark))
    end_marks = holdings[holdings.date.eq(model.dates[-1])].set_index("code")
    episodes = pd.DataFrame(spells)
    episodes["start_date"] = episodes.start.map(dict(enumerate(model.dates)))
    episodes["end_date"] = episodes.end.map(dict(enumerate(model.dates)))
    episodes["status"] = np.where(episodes.end.ge(0), "CLOSED", "OPEN")
    episodes["end_mark_value"] = np.where(episodes.status.eq("OPEN"), episodes.code.map(end_marks.value), 0.)
    episodes["net_pnl_twd"] = episodes.sell_proceeds + episodes.end_mark_value - episodes.buy_cost
    episodes["net_return"] = episodes.net_pnl_twd / episodes.buy_cost
    episodes["fees_twd"] = episodes.buy_commission + episodes.sell_commission + episodes.sell_tax
    episodes["same_fill_zero_fee_profit_twd"] = episodes.net_pnl_twd + episodes.fees_twd
    episodes["same_fill_zero_fee_return"] = episodes.same_fill_zero_fee_profit_twd / (episodes.buy_cost-episodes.buy_commission)
    episodes["same_event_zero_slip_profit_twd"] = episodes.net_pnl_twd + episodes.fixed_quote_slip
    episodes["holding_sessions"] = np.where(episodes.end.ge(0), episodes.end, len(model.dates)-1)-episodes.start
    archive = read(ARCHIVE)
    for name in ("episode_id", "code", "start_date", "end_date", "status", "action_days", "same_day_reentry",
                 "buy_tickets", "sell_tickets"):
        pd.testing.assert_series_equal(episodes[name], archive[name], check_dtype=False)
    for name, other in (("quantity","quantity"),("buy_cost","buy_cost"),("sell_proceeds","sell_proceeds"),
                        ("end_mark_value","end_mark_value"),("net_return","model_return")):
        np.testing.assert_allclose(episodes[name], archive[other], atol=1e-7, rtol=1e-9)
    attr = read(WALLET / "stock_attribution.csv").set_index("code").net_pnl
    actual = episodes.groupby("code").net_pnl_twd.sum().subtract(attr, fill_value=0)
    nav = read(WALLET / "daily_account.csv")
    np.testing.assert_allclose(actual, 0, atol=1e-5)
    np.testing.assert_allclose(episodes.net_pnl_twd.sum(), nav.nav.iloc[-1]-1_000_000, atol=1e-5)
    np.testing.assert_allclose(episodes.fees_twd.sum(), fills.fee.sum(), atol=1e-6)
    return episodes, pd.DataFrame(snapshots), dict(
        archived_fills=len(fills), holdings_reconciled=len(holdings), max_position_qty_error=max_qty_error,
        max_stock_pnl_error_twd=float(actual.abs().max()), final_nav_twd=float(nav.nav.iloc[-1]))


def sell_charges(quantity, price):
    board, odd = divmod(int(quantity), 1000)
    board_notional = board*1000*price
    odd_notional = odd*price
    return ((max(20., board_notional*FEE) if board else 0.)
            + (max(1., odd_notional*FEE) if odd else 0.)
            + (board_notional+odd_notional)*TAX)


def close_cash_return(quantity, mark, already_received, cost):
    return (already_received + int(quantity)*mark - sell_charges(quantity, mark))/cost-1.


def session_sale(model, session, code, quantity, mark, stale=False):
    column = model.ci[code]
    trade = session+1
    result = dict(status="OUTSIDE_WINDOW", next_date=None, sold=0., sale_net=0., fee=0., price=np.nan,
                  preopen_cap=np.nan, ticket_status=None)
    if trade >= len(model.dates):
        return result
    result["next_date"] = model.dates[trade]
    if stale or not model.valid[session,column] or not np.isclose(mark, model.panel["close"][session,column], atol=1e-8, rtol=1e-12):
        return dict(result, status="STALE_SIGNAL_MARK")
    if not model.normal_action[trade,column]:
        return dict(result, status="NEXT_SESSION_ACTION")
    if not model.valid[trade,column]:
        return dict(result, status="INVALID_NEXT_BAR")
    if quantity < 1.:
        return dict(result, status="FRACTION_ONLY")
    trial = model.probe("SELL", trade, column, mark, quantity, 0., quantity)
    sold = trial.get("filled_qty",0.)
    ticket = trial.get("ticket_status")
    preopen_cap = trial.get("prior20_avg_volume", np.nan)
    status = ("FULL_WHOLE" if sold >= int(quantity) else
              "PARTIAL_WHOLE" if sold else ticket or trial["status"])
    if sold >= int(quantity) and quantity-int(quantity) > EPS:
        status = "WHOLE_WITH_FRACTION"
    return dict(result, status=status, sold=sold, sale_net=trial.get("fill_notional",0.)-trial.get("fill_fee",0.),
                fee=trial.get("fill_fee",0.), price=trial.get("vwap",np.nan),
                preopen_cap=int(np.floor(.05*preopen_cap)) if np.isfinite(preopen_cap) else np.nan,
                ticket_status=ticket)


def paths(model, episodes, snapshots, max_session):
    """Use exact archived inventory at each signal close. No other shadow positions."""
    originals = episodes.set_index("episode_id")
    records = []
    for row in snapshots[snapshots.session.le(max_session)].itertuples(index=False):
        episode = originals.loc[row.episode_id]
        end = int(episode.end)
        i = model.ci[row.code]
        causal = (not row.stale and np.isfinite(row.mark) and row.quantity >= 1.
                  and model.valid[row.session,i] and model.normal_action[row.session,i])
        seen = close_cash_return(row.quantity,row.mark,row.sell_proceeds,row.buy_cost) if causal else np.nan
        if row.original_exit:
            valuation = dict(status="ORIGINAL_MODEL_EXIT", next_date=None, sold=0., sale_net=0., fee=0.,
                             price=np.nan, preopen_cap=np.nan, ticket_status=None)
            executable = float(episode.net_return)
        elif row.session == max_session:
            valuation = dict(status="SEGMENT_END", next_date=None, sold=0., sale_net=0., fee=0.,
                             price=np.nan, preopen_cap=np.nan, ticket_status=None)
            executable = np.nan
        else:
            valuation = session_sale(model,row.session,row.code,row.quantity,row.mark,row.stale)
            executable = (row.sell_proceeds + valuation["sale_net"])/row.buy_cost-1. if valuation["status"] == "FULL_WHOLE" else np.nan
        fractional = row.quantity-int(row.quantity)
        partial_ret = np.nan
        if valuation["status"] == "WHOLE_WITH_FRACTION":
            partial_ret = (row.sell_proceeds+valuation["sale_net"]+fractional*row.mark)/row.buy_cost-1.
        records.append(dict(episode_id=row.episode_id, code=row.code, signal_date=model.dates[row.session],
                            session=row.session, age=row.age, held_quantity=row.quantity, buy_cost_twd=row.buy_cost,
                            original_sales_twd=row.sell_proceeds, days_with_synthetic_action=row.action_days,
                            marked_return=seen, executable_net_return=executable, residual_marked_return=partial_ret,
                            original_ends_on_trial_day=bool(end == row.session+1), **valuation))
    return pd.DataFrame(records)


def checkpoints(model, episodes, snapshots, observations):
    """Report every fixed horizon including separately priced post-exit shadows."""
    first = snapshots[snapshots.age.eq(0) & ~snapshots.original_exit].set_index("episode_id")
    lookup = observations.set_index(["episode_id","age"])
    rows = []
    for ep in episodes.itertuples(index=False):
        for age in HORIZONS:
            signal = ep.start+age
            if signal >= len(model.dates):
                rows.append(dict(episode_id=ep.episode_id, code=ep.code, horizon=age, status="OUTSIDE_WINDOW"))
            elif ep.end == -1 or signal <= ep.end:
                record = lookup.loc[(ep.episode_id,age)].to_dict()
                rows.append(dict(record, episode_id=ep.episode_id, horizon=age))
            else:
                item = first.loc[ep.episode_id] if ep.episode_id in first.index else None
                col = model.ci[ep.code]
                status, value, next_date = "SHADOW_NO_CLOSE_INVENTORY", np.nan, None
                if item is not None and not model.normal_action[ep.start+1:signal+1,col].all():
                    status = "SHADOW_SYNTHETIC_ACTION"
                elif item is not None:
                    trial = session_sale(model,signal,ep.code,item.quantity,model.panel["close"][signal,col])
                    status = "SHADOW_"+trial["status"]
                    next_date = trial["next_date"]
                    if trial["status"] == "FULL_WHOLE":
                        value = (item.sell_proceeds+trial["sale_net"])/item.buy_cost-1.
                rows.append(dict(episode_id=ep.episode_id,code=ep.code,horizon=age,status="AFTER_ORIGINAL_EXIT",
                                 signal_date=model.dates[signal],shadow_status=status,
                                 shadow_next_date=next_date,shadow_net_return=value))
        if ep.end >= 0:
            record = lookup.loc[(ep.episode_id,ep.holding_sessions)].to_dict()
            rows.append(dict(record, episode_id=ep.episode_id, horizon="original_exit"))
        else:
            rows.append(dict(episode_id=ep.episode_id,code=ep.code,horizon="original_exit",status="OPEN_AT_CUTOFF"))
    frame = pd.DataFrame(rows)
    if "shadow_net_return" not in frame:
        frame["shadow_net_return"] = np.nan
    return frame
