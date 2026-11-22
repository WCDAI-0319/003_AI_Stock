"""Exercise the transition and successor using captured data through a test shim.

The shim uses archived 11/10 state and later official rows. It does not change
the production source reader or pretend those rows were downloaded on the day.
"""
import contextlib
import io
from pathlib import Path
import shutil
from unittest.mock import patch

from paper_cutover import NEW, run
from paper_rules import digest, ticket_key
from replay_paper import CHECKPOINT, DATA, FROZEN, PRIOR, RECENT, original, read, saved


def fixture(parent):
    dest = parent / 'checkpoint'
    shutil.copytree(CHECKPOINT, dest)
    manifest, account, decision, state = original.check_checkpoint(dest)
    state['identity'] = saved.dependency_identity()
    decision['state_sha256'] = saved.digest(state)
    original.write(dest/'next_state.json', state)
    original.write(dest/'decision.json', decision)
    manifest['files'] = {name: digest(dest / name) for name in manifest['files']}
    original.write(dest/'checkpoint193.json', manifest)
    return dest, account, decision


def archival_source_files():
    source_files = original.cli.source_files
    _, prior, identities = source_files(PRIOR/'capture_cli_20261110/sources.json', '2026-11-10')
    actions = read(RECENT/'actions.body')
    from official_inputs import roc_date

    def open_fixture(_, day):
        if day not in ('2026-11-11', '2026-11-12', '2026-11-13'):
            raise ValueError('test only covers three archived days')
        manifest = dict(actions_start='2026-11-05', actions_end='2026-11-24', calendar_end='2026-11-30')
        src = dict(prior, quotes=read(RECENT/(day+'.body')), actions=actions, upcoming=[
            {'Code': row[1], 'Date': row[0]} for row in actions['data'] if roc_date(row[0]) > day
        ])
        proof = dict(identities)
        for name in ('revenue', 'companies'):
            src[name+'_previous'] = src[name+'_current']
            proof[name+'_previous'] = proof[name+'_current']
        for tag, dated in (('quotes', day), ('actions', 'actions')):
            receipt = read(RECENT/(dated+'.receipt.json'))
            if digest(RECENT/(dated+'.body')) != receipt['sha256']:
                raise ValueError('fixture hash mismatch')
            proof[tag] = dict(body_sha256=receipt['sha256'], captured_utc=receipt['captured_utc'],
                              label='ARCHIVAL_CAPTURE_FIXTURE')
        return manifest, src, proof

    return open_fixture


def main():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(prefix='paper_cutover_test_', dir=DATA) as wd:
        home = Path(wd).resolve()
        start, account, original_plan = fixture(home)
        ledger = home/'transactions'
        initial_hash = digest(start/'checkpoint193.json')
        s1, s2, s3 = (home/'fixture11.json', home/'fixture12.json', home/'fixture13.json')
        original.write(s1, {'day': 11, 'fixture': 'retrospective'})
        original.write(s2, {'day': 12, 'fixture': 'retrospective'})
        original.write(s3, {'day': 13, 'fixture': 'retrospective'})
        with patch.object(original.cli, 'source_files', archival_source_files()):
            results = []
            def invoke(cp, src):
                stream = io.StringIO()
                with contextlib.redirect_stdout(stream):
                    run(FROZEN, cp, src, ledger, initial_hash)
                results.append(stream.getvalue().strip())
            invoke(start, s1)
            invoke(start, s1)
            transition = ledger/'2026-11-11'
            _, following_account, plan, state = original.check_checkpoint(transition)
            actual = read(transition/'settlement.json')
            old_orders = original_plan['plan']['tickets']
            assert [o['code'] for o in old_orders] == [o['code'] for o in actual['tickets']]
            assert plan['plan']['signal'] == '2026-11-11' and plan['plan']['date'] == '2026-11-12'
            assert state['strategy'] == NEW
            assert actual['positions'] == following_account['positions']
            assert actual['bank_cash'] == following_account['bank_cash']
            assert actual['trade_obligations'] == following_account['trade_obligations']
            assert digest(start/'checkpoint193.json') == initial_hash
            first_plan = list(map(ticket_key, plan['plan']['tickets']))
            invoke(transition, s2)
            invoke(transition, s2)
            following = ledger/'2026-11-12'
            _, _, next_plan, next_state = original.check_checkpoint(following)
            assert next_plan['plan']['date'] == '2026-11-13' and next_plan['plan']['tickets']
            assert next_state['strategy'] == NEW
            invoke(following, s3)
            added_day = read(ledger/'2026-11-13/settlement.json')
            assert added_day['fills']
            s2.write_text('different sources input digest', encoding='utf-8')
            try:
                invoke(transition, s2)
            except ValueError as e:
                assert 'session already exists with different inputs' in str(e)
            else:
                raise AssertionError('a changed request was accepted')
    assert [x.split('"')[3] for x in results] == ['COMMITTED','NOOP','COMMITTED','NOOP','COMMITTED']
    print('Archived-checkpoint transition and successor pass: legacy order settlement, first ADD plan,')
    print('liabilities preserved, repeat NOOP twice, changed request refused.')
    print('First ADD planned date 2026-11-12, tickets', len(first_plan))
    print('First ADD fills on 2026-11-13, archived fixture only, tickets', len(added_day['fills']))


if __name__ == '__main__':
    main()
