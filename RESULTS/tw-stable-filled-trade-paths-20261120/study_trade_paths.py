"""Test frozen exit and entry explanations on source-bound C/011 trade spells."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from trade_paths import (OUT, ROOT, LOCAL, SLOTS, WALLET, checkpoints, digest, paths,
                         read, reconstruct, verify_source, write_csv, write_json)

PERIODS = {"2017-2025": ("2017","2025"), "2017-2021": ("2017","2021"), "2022-2025": ("2022","2025"),
           "2022-2023": ("2022","2023"), "2024-2025": ("2024","2025")}
def window(frame, date, period):
    first, last = PERIODS[period]
    years = frame[date].astype(str).str[:4]
    return frame[years.between(first,last)]


def fields(episodes, obs, model, early):
    observations = {id_: rows for id_,rows in obs.groupby("episode_id",sort=False)}
    targets = read(WALLET/"stable_targets.csv").set_index(["date","code"])
    index = model.features_source["index"]
    out = []
    for episode in episodes.itertuples(index=False):
        code, start, eid = episode.code, episode.start, episode.episode_id
        col = model.ci[code]
        prior = model.di[episode.buy_signal]
        j = prior-10
        runup = np.nan
        if j >= 0 and model.valid[j:prior+1,col].all() and model.normal_action[j+1:prior+1,col].all():
            runup = model.panel["close"][prior,col]/model.panel["close"][j,col]-1.
        adjusted = index[prior,col]/index[j,col]-1. if j>=0 and np.isfinite(index[j:prior+1,col]).all() else np.nan
        target = targets.loc[(episode.start_date,code)] if (episode.start_date,code) in targets.index else None
        wait = start-model.di[target.first_eligible_session] if target is not None else np.nan
        base = dict(episode_id=eid, buy_session=start, prior10_runup=runup, e_adjusted_prior10=adjusted,
                    prior10_group=("UNKNOWN" if not np.isfinite(runup) else "<=0%" if runup<=0
                                   else "0-5%" if runup<=.05 else "5-10%" if runup<=.10 else ">10%"),
                    c_selection_wait=wait, e_active=bool(early["active"][prior,col]),
                    e_trigger=bool(early["trigger"][prior,col]), c_0050_market=int(model.features["market"][prior]),
                    c_risk=float(model.features["downside"][prior,col]),
                    c_adjusted60=float(model.features["trend"][prior,col]),
                    quarter=str(pd.Period(episode.start_date,freq="Q")))
        group = observations.get(eid)
        if group is None:
            out.append(base)
            continue
        trail = group[group.age.gt(0) & ~group.status.eq("ORIGINAL_MODEL_EXIT") &
                      ~group.original_ends_on_trial_day & ~group.status.eq("SEGMENT_END")]
        usable = trail[trail.executable_net_return.notna()]
        d5 = group.loc[group.age.eq(5),"executable_net_return"]
        v5 = float(d5.iloc[0]) if len(d5) else np.nan
        if episode.status == "OPEN":
            path = "OPEN_RIGHT_CENSORED"
        elif episode.net_return < 0:
            path = ("PROFIT_GIVEBACK" if usable.executable_net_return.gt(0).any()
                    else "EARLY_LOSS_NO_OBS_RECOVERY" if v5 < 0 else "UNCLASSIFIED_LOSS")
        elif episode.net_return > 0:
            later = usable[usable.age.ge(5)]
            path = ("WIN_AFTER_OBS_LOSS" if later.executable_net_return.lt(0).any() or v5 < 0
                    else "WIN_NO_LATER_OBS_LOSS" if v5 > 0 and len(later)
                    else "UNCLASSIFIED_WIN")
        else:
            path = "FLAT"
        first_profit = usable.loc[usable.executable_net_return.gt(0),"session"]
        out.append(dict(base,path=path, session5_net_return=v5, possible_path_days=len(trail),
                        known_path_days=len(usable), gap_path_days=len(trail)-len(usable),
                        max_known_preexit_net_return=usable.executable_net_return.max(),
                        min_known_preexit_net_return=usable.executable_net_return.min(),
                        first_known_profit=min(first_profit,default=np.nan)))
    return episodes.merge(pd.DataFrame(out),on="episode_id",validate="1:1")


def protection(episodes, observations, model):
    cases = []
    nav = read(WALLET/"daily_account.csv").nav.to_numpy()
    threshold = (model.policy.get("exit_min_error",.002) if model.policy.get("exit_band") is not None
                 else model.cfg.get("sell_min_error",model.cfg.get("execution_min_error",.01)))
    spells = episodes.set_index("episode_id")
    for eid, group in observations.groupby("episode_id",sort=False):
        group = group.sort_values("session")
        ep = spells.loc[eid]
        col = model.ci[ep.code]
        armed = False
        native_exit = False
        for row in group.itertuples(index=False):
            j = row.session
            if j > ep.start and model.features["below"][j-1:j+1,col].all():
                native_exit = True
            if row.status == "ORIGINAL_MODEL_EXIT" or row.days_with_synthetic_action or not np.isfinite(row.marked_return):
                continue
            if native_exit:
                continue
            if row.marked_return >= .05:
                armed = True
            if not armed or not (0 < row.marked_return <= .03):
                continue
            # Keep the trigger even when next-session execution is not available.
            meets_minimum = row.held_quantity * model.panel["close"][j,col] >= threshold*nav[j]
            condition = row.status
            can_sell = condition == "FULL_WHOLE" and meets_minimum and not row.original_ends_on_trial_day
            if not meets_minimum:
                condition = "ORIGINAL_MIN_EXIT_SIZE"
            elif row.original_ends_on_trial_day:
                condition = "ORIGINAL_SPELL_END_ON_TRIAL_DAY"
            alt = row.executable_net_return if can_sell else np.nan
            diff = alt-ep.net_return if can_sell and ep.status=="CLOSED" else np.nan
            cases.append(dict(episode_id=eid, code=ep.code, date=row.signal_date, session=j, trial_day=row.next_date,
                              original_exit_date=ep.end_date, original_outcome=ep.status, original_net=ep.net_return,
                              marked_trigger=row.marked_return, sale_condition=condition, alt_net=alt,
                              alt_minus_original=diff, buy_cost_twd=ep.buy_cost,
                              diff_fixed_path_twd=alt*row.buy_cost_twd-ep.net_pnl_twd if np.isfinite(diff) else np.nan))
            break
    return pd.DataFrame(cases, columns=["episode_id","code","date","session","trial_day","original_exit_date",
        "original_outcome","original_net","marked_trigger","sale_condition","alt_net","alt_minus_original",
        "buy_cost_twd","diff_fixed_path_twd"])


def matched(episodes, period):
    a = window(window(episodes,"start_date",period),"end_date",period)
    a = a[a.c_0050_market.ge(0) & a.c_risk.notna() & a.c_selection_wait.notna()]
    treated = a[a.prior10_runup.gt(.05)].sort_values(["start","code","episode_id"])
    candidates = a[a.prior10_runup.gt(0) & a.prior10_runup.le(.05)]
    already_paired = set()
    out = []
    for case in treated.itertuples(index=False):
        pool = candidates[
            candidates.quarter.eq(case.quarter) & candidates.c_0050_market.eq(case.c_0050_market)
            & (candidates.start-case.start).abs().le(30) & (candidates.c_risk-case.c_risk).abs().le(.005)
            & candidates.code.ne(case.code) & ~candidates.episode_id.isin(already_paired)]
        if pool.empty:
            continue
        pool = pool.assign(time_distance=(pool.start-case.start).abs(), risk_distance=(pool.c_risk-case.c_risk).abs())
        peer = pool.sort_values(["time_distance","risk_distance","code","episode_id"]).iloc[0]
        already_paired.add(peer.episode_id)
        out.append(dict(period=period,treated_id=case.episode_id,code=case.code,date=case.start_date,session=case.start,
                        peer_id=peer.episode_id,peer_code=peer.code,peer_date=peer.start_date,peer_session=peer.start,
                        runup=case.prior10_runup,peer_runup=peer.prior10_runup,
                        outcome=case.net_return,peer_outcome=peer.net_return,
                        avoid_minus_unchanged_proxy=peer.net_return-case.net_return,
                        early_loss=case.path=="EARLY_LOSS_NO_OBS_RECOVERY",
                        peer_early_loss=peer.path=="EARLY_LOSS_NO_OBS_RECOVERY",
                        treated_wait=case.c_selection_wait,peer_wait=peer.c_selection_wait,
                        treated_e_overlap=case.e_active,peer_e_overlap=peer.e_active))
    return pd.DataFrame(out,columns=["period","treated_id","code","date","session","peer_id","peer_code","peer_date",
        "peer_session","runup","peer_runup","outcome","peer_outcome","avoid_minus_unchanged_proxy","early_loss",
        "peer_early_loss","treated_wait","peer_wait","treated_e_overlap","peer_e_overlap"])


def gates(episodes, exits, summarizer, periods):
    rows = []
    pairs = []
    for period in periods:
        trigger = window(window(exits,"date",period),"original_exit_date",period)
        verified = trigger[trigger.alt_minus_original.notna()]
        peer = matched(episodes,period)
        pairs.append(peer)
        for mechanism, all_cases, sample, outcome in (
            ("EXIT",trigger,verified,"alt_minus_original"), ("ENTRY",peer,peer,"avoid_minus_unchanged_proxy")
        ):
            mean, low, high, blocks = summarizer.block_ci(sample,outcome)
            median = sample[outcome].median()
            unique = sample.date.nunique()
            minimum = 4 if period in ("2022-2023","2024-2025") else 10
            passed = (unique >= minimum and median >= .02 and low > 0) if minimum == 10 else (unique >= minimum and median > 0)
            positive = sample[sample[outcome].gt(0)]
            rows.append(dict(mechanism=mechanism,period=period,cases=len(all_cases),usable=len(sample),
                             unique_dates=unique,unique_codes=sample.code.nunique(),positive=len(positive),
                             median_net_difference=median,date_mean_difference=mean,
                             block95_low=low,block95_high=high,n_blocks=blocks,passes_threshold=bool(passed)))
    return pd.DataFrame(rows), pd.concat(pairs,ignore_index=True)


def summarize(episodes, obs, points, exits, periods):
    table, timeline, sized, timing, caps = [], [], [], [], []
    for period in periods:
        f = window(episodes,"end_date",period)
        closed = f[f.status.eq("CLOSED")]
        opened = window(episodes[episodes.status.eq("OPEN")],"start_date",period)
        groups = [("CLOSED_ALL",closed), *list(closed.groupby("path")), ("OPEN_COHORT",opened)]
        for category, block in groups:
            counts = block.groupby("code").size()
            dates = block.groupby("end_date").size()
            winners = block[block.net_return.gt(0)].sort_values("net_pnl_twd",ascending=False)
            table.append(dict(period=period,path=category,episodes=len(block),codes=block.code.nunique(),
                              most_common_code=(counts.idxmax() if len(counts) else None),
                              max_single_code_count=int(counts.max()) if len(counts) else 0,
                              max_single_exit_date_count=int(dates.max()) if len(dates) else 0,
                              starts=block.start_date.nunique(),exits=block.end_date.nunique(),
                              median_holding_sessions=block.holding_sessions.median(),
                              gains=0 if category=="OPEN_COHORT" else len(winners),
                              winning_pnl_twd=0. if category=="OPEN_COHORT" else winners.net_pnl_twd.sum(),
                              top5_wins_twd=0. if category=="OPEN_COHORT" else winners.head(5).net_pnl_twd.sum(),
                              loss_twd=0. if category=="OPEN_COHORT" else block.loc[block.net_return.lt(0),"net_pnl_twd"].sum(),
                              net_pnl_twd=block.net_pnl_twd.sum(),costs_twd=block.fees_twd.sum(),
                              buy_commission_twd=block.buy_commission.sum(),sell_commission_twd=block.sell_commission.sum(),
                              sell_tax_twd=block.sell_tax.sum(),
                              marked_open_twd=block.end_mark_value.sum(),median_return=(np.nan if category=="OPEN_COHORT" else block.net_return.median()),
                              execution_coverage_days=block.known_path_days.sum(),uncertain_path_days=block.gap_path_days.sum(),
                              zero_fee_wins=None if category=="OPEN_COHORT" else int(block.same_fill_zero_fee_return.gt(0).sum()),
                              zero_fee_loser_flips=None if category=="OPEN_COHORT" else int((block.net_return.lt(0)&block.same_fill_zero_fee_profit_twd.gt(0)).sum())))
        closed_ids = closed.episode_id
        relevant = points[points.episode_id.isin(closed_ids)]
        for (horizon,status), group in relevant.groupby(["horizon","status"]):
            timeline.append(dict(period=period,horizon=horizon,status=status,count=len(group),
                                 known_trades=group.executable_net_return.notna().sum(),
                                 winning_trades=group.executable_net_return.gt(0).sum(),
                                 median_net_return=group.executable_net_return.median(),
                                 shadow_known=group.shadow_net_return.notna().sum(),
                                 shadow_median=group.shadow_net_return.median()))
        for category,block in closed.groupby(["path","prior10_group"]):
            sized.append(dict(period=period,path=category[0],preentry_group=category[1],episodes=len(block),
                              median_holding_sessions=block.holding_sessions.median(),pnl_twd=block.net_pnl_twd.sum(),
                              days_known=block.known_path_days.sum(),days_uncertain=block.gap_path_days.sum()))
        for category,block in closed.assign(duration=pd.cut(closed.holding_sessions,[-1,5,10,20,60,np.inf],
                                                            labels=["0-5","6-10","11-20","21-60","61+"])).groupby(
                                                            ["path","duration"],observed=True):
            timing.append(dict(period=period,path=category[0],holding_sessions=category[1],episodes=len(block),
                               pnl_twd=block.net_pnl_twd.sum()))
        before = obs[obs.episode_id.isin(closed_ids) & ~obs.status.eq("ORIGINAL_MODEL_EXIT")
                     & ~obs.original_ends_on_trial_day & obs.age.gt(0)]
        profitable = before[before.executable_net_return.gt(0)].copy()
        profitable["executable_pnl_twd"] = profitable.executable_net_return*profitable.buy_cost_twd
        oracle = profitable.groupby("episode_id").executable_pnl_twd.max()
        losers = closed[closed.net_return.lt(0)]
        rescues = losers.join(oracle.rename("oracle_pnl_twd"),on="episode_id").dropna(subset=["oracle_pnl_twd"])
        selected = window(window(exits,"date",period),"original_exit_date",period)
        cut = closed[closed.prior10_runup.gt(.05)]
        caps.append(dict(period=period,losers=len(losers),oracle_observed_positive_losers=len(rescues),
                         oracle_upper_bound_known_wins=len(rescues)+int(closed.net_return.gt(0).sum()),
                         oracle_upper_bound_known_win_rate=(len(rescues)+int(closed.net_return.gt(0).sum()))/len(closed),
                         oracle_difference_twd=(rescues.oracle_pnl_twd-rescues.net_pnl_twd).sum(),
                         oracle_avoidable_original_losses_twd=-rescues.net_pnl_twd.sum(),
                         exit_triggers=len(selected),exit_rescued_losses=(selected.original_net.lt(0)&selected.alt_net.gt(0)).sum(),
                         exit_available_dates=selected[selected.alt_net.notna()].date.nunique(),
                         exit_original_winners_selected=selected.original_net.gt(0).sum(),
                         exit_original_winners_at_least_20pct=selected.original_net.ge(.20).sum(),
                         exit_winner_pnl_cut_twd=-selected.loc[selected.original_net.gt(0),"diff_fixed_path_twd"].clip(upper=0).sum(),
                         exit_sum_fixed_path_twd=selected.diff_fixed_path_twd.sum(),
                         entry_denominator=len(closed),entry_known=closed.prior10_runup.notna().sum(),entry_treated=len(cut),
                         entry_treated_losers=cut.net_return.lt(0).sum(),entry_treated_winners=cut.net_return.gt(0).sum(),
                         entry_treated_20pct_winners=cut.net_return.ge(.2).sum(),entry_e_active=cut.e_active.sum(),
                         entry_above_e_ceiling=cut.e_adjusted_prior10.gt(.10).sum(),
                         entry_treated_wait_median=cut.c_selection_wait.median(),entry_ordinary_wait_median=closed.loc[
                             closed.prior10_runup.gt(0)&closed.prior10_runup.le(.05),"c_selection_wait"].median(),
                         entry_original_winner_twd=cut.loc[cut.net_return.gt(0),"net_pnl_twd"].sum(),
                         entry_original_losses_twd=-cut.loc[cut.net_return.lt(0),"net_pnl_twd"].sum()))
    return map(pd.DataFrame,(table,timeline,sized,timing,caps))


def main():
    args = argparse.ArgumentParser()
    args.add_argument("stage",choices=["dev","full"])
    stage = args.parse_args().stage
    LOCAL.mkdir(parents=True,exist_ok=True)
    if stage == "full":
        frozen = json.loads((LOCAL/"DEVELOPMENT.json").read_bytes())
        assert frozen["protocol_sha256"] == digest(OUT/"PROTOCOL.md")
        assert frozen["study_sha256"] == digest(Path(__file__)) and frozen["paths_sha256"] == digest(OUT/"trade_paths.py")
    inputs = verify_source()
    sys.path.insert(0,str(SLOTS))
    import diagnose_slots as slots
    import early_signal
    sys.path.insert(0,str(ROOT/"RESULTS/tw-stable-sector-pullback-20261120"))
    import study_pullback as statistics
    model = slots.Model()
    assert model.sources[slots.FEATURES.relative_to(ROOT).as_posix()] == "22299f2e0e4a86526f1e9ed552363184e744359e0b3fc4506932b5df65d88135"
    episodes,snapshots,audit = reconstruct(model)
    closed = episodes[episodes.status.eq("CLOSED")]
    assert len(closed)==195 and len(episodes)==253 and closed.net_return.gt(0).sum()==71
    if stage == "dev":
        selected = episodes[episodes.end_date.fillna("").le("2021-12-31") & episodes.end.ge(0)]
        source = snapshots[snapshots.episode_id.isin(selected.episode_id)]
        limit = int(np.searchsorted(model.dates,"2022-01-01")-1)
        observations = paths(model,selected,source,limit)
        episodes = selected
        periods = ["2017-2021"]
    else:
        observations = paths(model,episodes,snapshots,len(model.dates)-1)
        periods = list(PERIODS)
    early = early_signal.build_early_signal(model.panel,model.features_source["index"],model.features)
    episodes = fields(episodes, observations, model,early)
    exits = protection(episodes,observations,model)
    decision,pairs = gates(episodes,exits,statistics,periods)
    print(decision.to_string(index=False),flush=True)
    if stage == "dev":
        summary = dict(protocol_sha256=digest(OUT/"PROTOCOL.md"),study_sha256=digest(Path(__file__)),
                       paths_sha256=digest(OUT/"trade_paths.py"), period_end=str(model.dates[limit]),
                       closed_observed=len(episodes), results_csv=decision.to_csv(index=False,lineterminator="\n"))
        write_json(LOCAL/"DEVELOPMENT.json",summary)
        return
    dev = decision[decision.period.eq("2017-2021")]
    assert dev.to_csv(index=False,lineterminator="\n")==frozen["results_csv"]
    points = checkpoints(model,episodes,snapshots,observations)
    table,timeline,sized,timing,caps = summarize(episodes,observations,points,exits,periods)
    print(table[(table.period=="2017-2025")][["path","episodes","net_pnl_twd","median_return","marked_open_twd"]].to_string(index=False),flush=True)
    print(caps.to_string(index=False),flush=True)
    nav = read(SLOTS/"ACCOUNT_COMPARISON.csv")
    matched_exposure = read(SLOTS/"EXPOSURE_MATCH.csv")
    comparator = nav[nav.arm.isin(["C","B0","0050"]) & nav.window.str.contains("–")].merge(matched_exposure,
                                                                         on=["arm","window"],validate="1:1")
    outputs = (("EPISODES.csv",episodes),("PATH_DAILY.csv.gz",observations),("HORIZONS.csv.gz",points),
                       ("PATH_SUMMARY.csv",table),("HORIZON_COVERAGE.csv",timeline),("RUNUP_CROSSTAB.csv",sized),
                       ("DURATION_CROSSTAB.csv",timing),("EXIT_SIGNALS.csv",exits),("ENTRY_MATCHES.csv",pairs),
                       ("CANDIDATE_GATE.csv",decision),("BOUND_AND_COVERAGE.csv",caps),
                       ("BASELINE_COMPARISON.csv",comparator))
    for name,frame in outputs:
        write_csv(OUT,name,frame)
    eligible = decision[decision.period.ne("2017-2025")].groupby("mechanism").passes_threshold.all()
    write_json(OUT/"AUDIT.json",dict(audit, sources=inputs["inputs"], checked_source_files=model.sources,
                                   development=frozen, holdout_2026="SEALED", new_accounts=0,
                                   development_rows_reproduced=True, stage_counts={
                                      "closed":int(episodes.status.eq("CLOSED").sum()),
                                      "wins":int((episodes.status.eq("CLOSED")&episodes.net_return.gt(0)).sum()),
                                      "open":int(episodes.status.eq("OPEN").sum())},
                                   next_session_only=True, passed={key:bool(value) for key,value in eligible.items()}, files={name:digest(OUT/name) for name,_ in outputs}))


if __name__=="__main__":
    main()
