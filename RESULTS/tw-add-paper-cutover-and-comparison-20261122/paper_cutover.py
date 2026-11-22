"""ADD continuation using the original 193 runtime and one pinned transition."""
import argparse
import inspect
import json
from pathlib import Path
import sys

import numpy as np

from paper_rules import SOURCES, RESULTS, attach_planner, digest, execution_011, settle_adapter

OLD = 'original_A_strong_recycle'
NEW = 'ADD_PAPER_011'


def bind_transition(strategy, checkpoint_sha, initial_sha):
    if strategy == OLD and checkpoint_sha == initial_sha:
        return 'TRANSITION'
    if strategy == NEW and checkpoint_sha != initial_sha:
        return 'ADD'
    if strategy in (OLD, NEW):
        raise ValueError('initial binding does not match checkpoint strategy')
    raise ValueError('unrecognized checkpoint strategy')


def replacement(text, old, new):
    if text.count(old) != 1:
        raise ValueError('frozen runtime anchor differs: ' + old)
    return text.replace(old, new, 1)


def add_identity(legacy, initial_sha):
    return dict(legacy, add_paper_011={
        'initial_checkpoint193_sha256': initial_sha,
        'overlay_sha256': digest(Path(__file__)),
        'rules_sha256': digest(Path(__file__).with_name('paper_rules.py')),
        'frozen_rule_sha256': {key: digest(RESULTS / ref[0]) for key, ref in SOURCES.items()},
    })


def add_planner(saved, capacity, legacy_check, identity):
    def wrap(quality, calc, stock, panel, day):
        axis = dict(panel, dates=np.append(panel['dates'], day))
        for name in ('volume', 'close'):
            axis[name] = np.concatenate((panel[name], np.full((1, len(panel['codes'])), np.nan)), axis=0)
        return attach_planner(quality, calc.kernel, stock, axis['dates'], axis, capacity, 'ADD')[:2]

    source = inspect.getsource(saved.plan)
    source = replacement(source, "if state['strategy']!='original_A_strong_recycle':",
                         "if state['strategy'] not in (old_strategy, new_strategy):")
    source = replacement(source, "core=dict(cfg,max_orders=cfg.get('action_budget',15),outer_ticket_cap=15)",
                         "core=dict(cfg,max_orders=len(codes)+1,outer_ticket_cap=2*len(codes)+2); quality,mapper=wrap(quality,calc,stock,panel,account['order_date'])")
    source = replacement(source, "tickets=calc.kernel.map_tickets(intents,account['order_date'],15)",
                         "tickets=mapper(intents,account['order_date'],core['outer_ticket_cap'])")
    source = replacement(source, "'strategy':'original_A_strong_recycle','last_signal_date'",
                         "'strategy':new_strategy,'last_signal_date'")
    source = replacement(source, "'identity':ident,'codes'",
                         "'identity':next_identity,'codes'")
    scope = dict(saved.__dict__, dependency_identity=legacy_check, wrap=wrap,
                 old_strategy=OLD, new_strategy=NEW, next_identity=identity)
    exec(compile(source, '<guarded-add-paper-planner>', 'exec'), scope)
    return scope['plan']


def run(runtime_parent, checkpoint, sources, output_root, initial_sha):
    import re
    if not re.fullmatch('[0-9a-f]{64}', initial_sha):
        raise ValueError('expected exact initial checkpoint SHA-256')
    if not all(p.is_absolute() for p in (runtime_parent, checkpoint, sources, output_root)):
        raise ValueError('absolute paths required')
    sys.path.insert(0, str(runtime_parent / 'strategy193_final'))
    import daily193 as daily
    import planner193 as saved
    from fubon_cost_netting_replay import research_engine, replace_once

    terminal = daily.read(checkpoint / 'decision.json')
    if terminal.get('schema') == 'strategy193.final.v1':
        if daily.read(checkpoint/'next_state.json').get('strategy') != NEW:
            raise ValueError('terminal checkpoint has no ADD transition')
        return daily.summarize(checkpoint)

    _, account, _, state = daily.check_checkpoint(checkpoint)
    checkpoint_sha = digest(checkpoint / 'checkpoint193.json')
    phase = bind_transition(state['strategy'], checkpoint_sha, initial_sha)
    if phase == 'TRANSITION' and account['order_date'] >= '2026-11-30':
        raise ValueError('no opportunity to plan ADD before the agreed terminal date')
    legacy = saved.dependency_identity()
    identity = add_identity(legacy, initial_sha)
    expected = legacy if phase == 'TRANSITION' else identity
    if state['identity'] != expected:
        raise ValueError('checkpoint source/environment differs from current runtime')
    if account['pending_positions'] or account['dividend_claims']:
        raise ValueError('pending shares or claims require the formal corporate-action ledger')

    simulate, tax, commission, reserve = research_engine(True)
    executor, capacity = execution_011(simulate, saved.frozen.rt.simulate, replace_once, tax)
    next_plan = add_planner(saved, capacity, lambda: expected, identity)
    selected_settlement = daily.settle_fubon
    if phase == 'ADD':
        selected_settlement = settle_adapter(daily.daily_settlement, executor, replace_once, reserve, True)
    # The original transaction owns atomicity, no-op checks and chronology.
    transact = daily.transact
    legacy_plan, legacy_identity = saved.plan, saved.dependency_identity
    legacy_settlement, legacy_argv = daily.settle_fubon, sys.argv

    def guarded_transact(root, day, request, compute):
        proof = dict(request, add_cutover=identity['add_paper_011'], transition_phase=phase)
        return transact(root, day, proof, compute)

    try:
        saved.plan = next_plan
        saved.dependency_identity = lambda: expected
        daily.settle_fubon = selected_settlement
        daily.transact = guarded_transact
        sys.argv = [str(Path(daily.__file__)), '--checkpoint', str(checkpoint), '--sources',
                    str(sources), '--output-root', str(output_root)]
        return daily.main()
    finally:
        saved.plan, saved.dependency_identity = legacy_plan, legacy_identity
        daily.settle_fubon, daily.transact, sys.argv = legacy_settlement, transact, legacy_argv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-parent', type=Path, required=True)
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--sources', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--initial-checkpoint-sha256', required=True)
    args = parser.parse_args()
    result = run(args.runtime_parent.resolve(), args.checkpoint.resolve(), args.sources.resolve(),
                 args.output_root.resolve(), args.initial_checkpoint_sha256)
    if result is not None:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
