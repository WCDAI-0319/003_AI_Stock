"""Select a requested runtime and prepare one task. Native Agent dispatch is host-owned."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
sys.pycache_prefix = str(ROOT / 'DATA/local/pycache')
from jev_adapter import JevAdapter, reject_credentials


def _policies():
    return tuple(json.loads((ROOT / name).read_text(encoding='utf-8')) for name in [
        'CENTRAL/AI_RUNTIME_LEVELS.json', 'CENTRAL/SKILL_ROUTING_POLICY.json'])


def _class_profile(work_class, runtimes, reason=None):
    if not isinstance(work_class, str) or work_class not in runtimes['work_classes']:
        raise ValueError('EXPLICIT_UNIQUE_WORK_CLASS_REQUIRED')
    entry = runtimes['work_classes'][work_class]
    if entry.get('reason_required') and (not isinstance(reason, str) or not reason.strip()):
        raise ValueError('SPECIFIC_CLASS_REASON_REQUIRED')
    return entry['profile']


def route_task(kind, *, work_class=None, main_work_class=None, main_reason=None,
               fix_priority=None, fix_reason=None, governance_impact=None,
               deep=False, reason=None, profile=None, adviser=None, objective='',
               request_jev=False, material_change=False, uncertain=False, sensitive_inputs=None):
    reject_credentials({'objective': objective, 'reason': reason, 'main_reason': main_reason,
                        'fix_reason': fix_reason})
    runtimes, policy = _policies()
    if kind not in policy['tasks']:
        raise ValueError('unknown task kind')
    task = policy['tasks'][kind]
    selected = _class_profile(work_class, runtimes, reason)
    if deep and work_class != 'L4':
        raise ValueError('DEEP_CLASS_CONFLICT: use L4 with a specific reason')
    if any(x is not None for x in [fix_priority, fix_reason, governance_impact]):
        if (fix_priority not in runtimes['fix_priorities'] or not isinstance(fix_reason, str)
                or not fix_reason.strip() or governance_impact not in runtimes['governance_impacts']):
            raise ValueError('GOVERNANCE_PRIORITY_IMPACT_AND_REASON_REQUIRED')
        if runtimes['governance_impacts'][governance_impact] != work_class:
            raise ValueError('GOVERNANCE_IMPACT_CLASS_CONFLICT')
    eligible = [selected]
    if profile is not None:
        if profile not in runtimes['profiles']:
            raise ValueError('unknown runtime profile')
        # Historical manual profiles retain their original meanings, never aliases.
        if profile != selected and not runtimes['profiles'][profile].get('legacy'):
            raise ValueError('PROFILE_CLASS_CONFLICT')
        selected = profile
    main = dict(recommended_main_work_class='UNKNOWN', recommended_main_profile='UNKNOWN',
                recommended_main_model='UNKNOWN', recommended_main_effort='UNKNOWN',
                main_recommendation_reason=main_reason)
    if main_work_class is not None:
        if not isinstance(main_reason, str) or not main_reason.strip():
            raise ValueError('MAIN_RECOMMENDATION_REASON_REQUIRED')
        main_profile = _class_profile(main_work_class, runtimes, main_reason)
        entry = runtimes['profiles'][main_profile]
        main.update(recommended_main_work_class=main_work_class, recommended_main_profile=main_profile,
                    recommended_main_model=entry['model'], recommended_main_effort=entry['reasoning'])
    # Metadata or a narrow change+domain description establishes need. A task
    # kind alone never loads credentials; ordinary read/status remains local.
    change = re.search(r'integrat|modif|chang|fix|optimiz|整合|修改|修補|優化', objective, re.I)
    domain = re.search(r'account|settle|funding|reservation|capital|跨策略|帳務|交割|買力|預留', objective, re.I)
    read_only = re.match(r'^\s*(?:(?:read|check|inspect|show|list|status)\b|dispatch\s+status\b|查看|查詢|讀取|檢查|列出)', objective, re.I)
    need = []
    if request_jev or adviser is not None: need.append('explicit_request')
    if uncertain: need.append('uncertain_runtime_choice')
    if material_change or (change and domain and not read_only): need.append('material_interface_or_accounting_change')
    triggers = [n for n in need if n in policy['jev']['triggers']]
    adapter = None
    advice = {'status': 'not_requested'}
    automatic = runtimes['profiles'][selected]['automatic']
    if triggers:
        if profile is not None:
            advice = {'status': 'skipped', 'reason': 'EXPLICIT_PROFILE'}
        elif not automatic:
            advice = {'status': 'skipped', 'reason': 'MANUAL_PROFILE'}
        elif len(eligible) == 1:
            advice = {'status': 'skipped', 'reason': 'UNIQUE_ROUTE'}
        else:
            if adviser is None:
                settings = policy['jev']
                adapter = JevAdapter(model=settings['model'], timeout=settings['timeout_seconds'],
                                     max_payload_bytes=settings['max_payload_bytes'])
                adviser = adapter.choose
            state = {'kind': kind, 'objective_summary': objective[:1500],
                     'deep_reason': reason, 'default_profile': selected, 'skills': task['skills']}
            options = {p: ' / '.join([runtimes['profiles'][p]['model'],
                                      runtimes['profiles'][p]['reasoning']]) for p in eligible}
            try:
                received = adviser(state, options, 'Which eligible runtime best fits this task?')
                if not isinstance(received, dict):
                    raise ValueError('invalid advice')
                reject_credentials(received)
                if received.get('status') == 'success' and received.get('choice') in eligible:
                    selected = received['choice']
                    advice = {key: received[key] for key in [
                        'status', 'choice', 'confidence', 'probabilities', 'model', 'usage', 'latency_ms',
                        'credential_source']
                              if key in received}
                elif received.get('status') == 'unavailable':
                    safe_reason = received.get('reason', '')
                    if not re.fullmatch(r'[A-Z_0-9]{1,50}', str(safe_reason)):
                        safe_reason = 'SERVICE_UNAVAILABLE'
                    advice = {'status': 'unavailable', 'reason': safe_reason}
                else:
                    advice = {'status': 'invalid', 'reason': 'INELIGIBLE_OR_INVALID_ADVICE'}
            except Exception:
                advice = {'status': 'unavailable', 'reason': 'ADVISER_FAILED'}
    runtime = runtimes['profiles'][selected]
    result = {'kind': kind, 'profile': selected, 'requested_model': runtime['model'],
            'requested_reasoning': runtime['reasoning'], 'reason': reason,
            'skills': list(task['skills']), 'automatic': runtime['automatic'],
            'work_class': work_class, 'eligible_profiles': eligible, **main,
            'fix_priority': fix_priority, 'fix_reason': fix_reason, 'governance_impact': governance_impact,
            'requires_user_decision': not runtime['automatic'],
            'execution_allowed': runtime['automatic'], 'authorization_changed': False,
            'native_work_started': False, 'observed_runtime': None, 'jev': advice, 'jev_triggers': triggers,
            'note': 'Runtime request only; task scope and actual host admission remain separate.'}
    if adapter is not None:
        adapter.check_sensitive({'objective': objective, 'reason': reason,
                                 'inputs': sensitive_inputs, 'route': result})
    return result


def _reserved(name):
    return name.split('.')[0].casefold() in {
        'con', 'prn', 'aux', 'nul', *(f'com{x}' for x in range(1, 10)),
        *(f'lpt{x}' for x in range(1, 10))}


def _write_scopes(scopes, root):
    if not scopes:
        raise ValueError('specific write scopes required')
    manifest = json.loads((ROOT / 'HISTORY/COPY_MANIFEST.json').read_text(encoding='utf-8'))
    protected = [Path(item['destination']).as_posix().casefold() for item in manifest['files']]
    protected += ['initial_files', 'history/research_snapshots', 'history/code_snapshots',
                  'model/c1_execution_activation_20261014']
    normalized = []
    for text in scopes:
        if not isinstance(text, str) or PureWindowsPath(text).drive or ':' in text:
            raise ValueError('write scopes must be checkout-relative')
        relative = Path(text.replace('\\', '/'))
        if (relative.is_absolute() or '..' in relative.parts or not relative.parts
                or any(p.endswith(('.', ' ')) or _reserved(p) for p in relative.parts)):
            raise ValueError('invalid write scope')
        destination = (root / relative).resolve()
        if destination == root or not destination.is_relative_to(root):
            raise ValueError('write scope escapes checkout')
        value = destination.relative_to(root).as_posix()
        comparison = value.casefold()
        if any(comparison == p or p.startswith(comparison + '/')
               or comparison.startswith(p + '/') for p in protected):
            raise ValueError('write scope includes immutable evidence; use a new working version')
        normalized.append(value)
    return normalized


def git_blob_sha(path):
    data = Path(path).read_bytes()
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def _header(path):
    text = Path(path).read_text(encoding='utf-8').split('\n## ', 1)[0]
    fields = {}
    for key, value in re.findall(r'^([a-z_]+):\s*(.*?)\s*$', text, re.M):
        if key in fields:
            raise ValueError('AMBIGUOUS_STATE_HEADER')
        fields[key] = value
    return fields


def check_publication(next_task_id, *, expected_input_sha, expected_state_sha,
                      remote_input_sha, remote_state_sha, user_says_running=False, root=ROOT):
    """Read-only optimistic check; caller must supply fresh remote blobs.

    This does not publish or constrain a GitHub connector that bypasses it.
    A later publisher still needs conditional blob updates/non-force push.
    """
    if user_says_running:
        raise ValueError('WRITER_REPORTED_RUNNING')
    if not re.fullmatch(r'[a-z][a-z0-9_-]{1,63}', next_task_id) or _reserved(next_task_id):
        raise ValueError('INVALID_NEXT_TASK')
    root = Path(root).resolve()
    inp, state = (root / 'CENTRAL' / x for x in ['CODEX_INPUT.md', 'CODEX_JOB_STATE.md'])
    if not inp.exists() or not state.exists():
        raise ValueError('STATE_EVIDENCE_REQUIRED')
    expected = [expected_input_sha, expected_state_sha]
    if any(not isinstance(x, str) or not re.fullmatch('[0-9a-f]{40}', x) for x in expected):
        raise ValueError('EXPECTED_BLOBS_REQUIRED')
    actual = [git_blob_sha(inp), git_blob_sha(state)]
    if actual != expected:
        raise ValueError('STALE_BLOB')
    if [remote_input_sha, remote_state_sha] != actual:
        raise ValueError('REMOTE_NOT_SYNCHRONIZED')
    i, st = _header(inp), _header(state)
    old = i.get('task_id')
    if not old or st.get('task_id') != old or st.get('input_blob_sha') != actual[0]:
        raise ValueError('STATE_IDENTITY_MISMATCH')
    if next_task_id == old or st.get('status') not in ['COMPLETE', 'CANCELLED']:
        raise ValueError('PUBLISHED_INPUT_IMMUTABLE')
    if not re.fullmatch(r'[a-z][a-z0-9_-]{1,63}', old):
        raise ValueError('INVALID_PREDECESSOR_TASK')
    task = root / 'RESULTS' / old / 'TASK.md'
    if not task.exists():
        raise ValueError('STOP_EVIDENCE_REQUIRED')
    evidence = _header(task)
    if evidence.get('writer_stopped') != 'true' or evidence.get('status') != st['status']:
        raise ValueError('STOP_EVIDENCE_REQUIRED')
    if st['status'] == 'COMPLETE' and (not re.fullmatch('[0-9a-f]{40}', st.get('completion_sha', ''))
                                     or evidence.get('completion_sha') != st['completion_sha']):
        raise ValueError('COMPLETION_IDENTITY_MISMATCH')
    return dict(status='READY_FOR_CONDITIONAL_PUBLICATION', next_task_id=next_task_id,
                predecessor=old, expected_input_sha=actual[0], expected_state_sha=actual[1],
                published=False, native_work_started=False,
                boundary='Local guard; fresh remote evidence and conditional publication remain caller-owned')


def prepare_subtask(spec, route, *, root=ROOT):
    """Package one planned job in the existing TASK, without writing or spawning."""
    reject_credentials({'spec': spec, 'route': route})
    required = ['task_id', 'subtask_id', 'role', 'objective', 'deliverable', 'decomposition_reason', 'reuse']
    if any(not isinstance(spec.get(k), str) or not spec[k].strip() for k in required):
        raise ValueError('SPECIFIC_SUBTASK_CONTRACT_REQUIRED')
    for key in ['task_id', 'subtask_id']:
        if not re.fullmatch(r'[a-z][a-z0-9_-]{1,63}', spec[key]) or _reserved(spec[key]):
            raise ValueError('INVALID_SUBTASK_ID')
    if spec['role'] not in ['read_only_reviewer', 'writer']:
        raise ValueError('EXPLICIT_ROLE_REQUIRED')
    if not route.get('execution_allowed'):
        raise ValueError('RUNTIME_USER_DECISION_REQUIRED')
    if route.get('recommended_main_profile', 'UNKNOWN') == 'UNKNOWN':
        raise ValueError('MAIN_RECOMMENDATION_REQUIRED')
    root = Path(root).resolve()
    reads = spec.get('read_scopes')
    if not isinstance(reads, list) or not reads:
        raise ValueError('EXACT_READ_SCOPES_REQUIRED')
    for name in reads:
        if not isinstance(name, str) or PureWindowsPath(name).drive or ':' in name:
            raise ValueError('INVALID_READ_SCOPE')
        path = Path(name.replace('\\', '/'))
        if path.is_absolute() or '..' in path.parts or not path.parts or not (root / path).resolve().is_relative_to(root):
            raise ValueError('INVALID_READ_SCOPE')
    reads = list(dict.fromkeys(reads))
    writes = spec.get('write_scopes')
    if not isinstance(writes, list) or (spec['role'] == 'read_only_reviewer' and writes):
        raise ValueError('READ_ONLY_ROLE_CANNOT_WRITE')
    if spec['role'] == 'writer':
        writes = _write_scopes(writes, root)
    criteria = spec.get('completion_criteria')
    if not isinstance(criteria, list) or not criteria or any(not isinstance(x, str) or not x.strip() for x in criteria):
        raise ValueError('CHECKABLE_COMPLETION_REQUIRED')
    deps = spec.get('dependencies')
    if not isinstance(deps, list) or any(not isinstance(x, str) or not x for x in deps):
        raise ValueError('EXPLICIT_DEPENDENCIES_REQUIRED')
    for key in ['expected_wall_seconds', 'expected_tokens']:
        value = spec.get(key, 'UNKNOWN')
        if value != 'UNKNOWN' and (not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0):
            raise ValueError('ESTIMATE_OR_UNKNOWN_REQUIRED')
    independent = spec.get('parallel_independent')
    current = spec.get('current_main_profile')
    if not isinstance(independent, bool) or current not in _policies()[0]['profiles']:
        raise ValueError('EXPLICIT_PARALLEL_AND_CURRENT_REQUESTED_PROFILE_REQUIRED')
    done = spec.get('completed_dependencies', [])
    if not isinstance(done, list) or any(not isinstance(x, str) for x in done):
        raise ValueError('COMPLETED_DEPENDENCIES_REQUIRED')
    required = independent or current != route['profile']
    ready = set(deps).issubset(done)
    schedule = 'parallel' if independent else 'sequential'
    if not ready:
        schedule = 'after_dependencies'
    elif not required:
        schedule = 'parent_inline'
    active = spec.get('active_write_scopes', [])
    if active:
        active = _write_scopes(active, root)
    def overlaps(a, b):
        a, b = a.casefold(), b.casefold()
        return a == b or a.startswith(b + '/') or b.startswith(a + '/')
    if any(overlaps(a, b) for a in writes for b in active):
        ready, schedule = False, 'blocked_scope_conflict'
    if route.get('fix_priority') == '暫不修':
        ready, schedule = False, 'deferred_not_authorized'
    existing = spec.get('existing_agent') or {}
    reuse = 'new_agent_required'
    if (existing.get('status') in ['idle', 'completed'] and existing.get('saved') is True
            and existing.get('context_fit') is True and existing.get('agent_id')):
        if existing.get('requested_profile') == route['profile']:
            reuse = 'reuse_requested_configuration'
        elif existing.get('can_reconfigure') is True:
            reuse = 'requires_host_reconfiguration'
    plan = dict(dispatch_required=required, ready_to_dispatch=required and ready, schedule=schedule,
                reuse_decision=reuse, runtime_configuration_certification='UNKNOWN',
                delegation_triggers=dict(parallel_independent=independent,
                                         different_requested_profile=current != route['profile']))
    packet = dict(spec, read_scopes=reads, write_scopes=writes, route=route, **plan, native_work_started=False,
                  observed_model='UNKNOWN', observed_effort='UNKNOWN', native_agent_id=None,
                  host_scope_enforcement='read/write contract; host sandbox not certified')
    packet['packet_sha256'] = hashlib.sha256(json.dumps(packet, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return packet


def integrate_subtask(packet, receipt):
    """Correlate host evidence; parent still reviews findings before acceptance."""
    reject_credentials({'packet': packet, 'receipt': receipt})
    content = {key: value for key, value in packet.items() if key != 'packet_sha256'}
    digest = hashlib.sha256(json.dumps(content, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if packet.get('packet_sha256') != digest:
        raise ValueError('SUBTASK_PACKET_CHANGED')
    for key in ['task_id', 'subtask_id', 'packet_sha256']:
        if receipt.get(key) != packet.get(key):
            raise ValueError('NATIVE_RECEIPT_IDENTITY_MISMATCH')
    if (receipt.get('native_tool') not in ['collaboration.spawn_agent', 'collaboration.followup_task']
            or not isinstance(receipt.get('agent_id'), str) or not receipt['agent_id']):
        raise ValueError('NATIVE_EVIDENCE_REQUIRED')
    completed = receipt.get('status') == 'completed' and isinstance(receipt.get('report'), str) and bool(receipt['report'].strip())
    started = completed or receipt.get('native_work_started') is True or receipt.get('status') == 'running'
    runtime = receipt.get('runtime_observation', {})
    witnessed = runtime.get('source') == 'host_tool_result' and bool(runtime.get('evidence_ref'))
    return dict(task_id=packet['task_id'], subtask_id=packet['subtask_id'],
                agent_id=receipt['agent_id'], native_tool=receipt['native_tool'],
                native_work_started=started, completed=completed,
                observed_model=runtime.get('model', 'UNKNOWN') if witnessed else 'UNKNOWN',
                observed_effort=runtime.get('effort', 'UNKNOWN') if witnessed else 'UNKNOWN',
                report=receipt.get('report', ''), integration_decision='PENDING_PARENT_REVIEW',
                note='Caller-supplied native receipt is correlated, not host authentication or task authorization')


def prepare_task(task_id, objective, deliverable, agent, write_scopes, route, *, inputs=(), root=ROOT):
    inputs = list(inputs)
    reject_credentials({'task_id': task_id, 'objective': objective, 'deliverable': deliverable,
                        'agent': agent, 'write_scopes': write_scopes, 'route': route, 'inputs': inputs})
    root = Path(root).resolve()
    if (not re.fullmatch(r'[a-z][a-z0-9_-]{1,63}', task_id) or _reserved(task_id)
            or not all(isinstance(s, str) and s.strip() for s in [objective, deliverable, agent])):
        raise ValueError('valid task id, objective, deliverable and responsible agent required')
    if not route.get('execution_allowed'):
        raise ValueError('manual runtime requires direct user choice; no task auto-prepared')
    published = root / 'CENTRAL/CODEX_INPUT.md'
    if published.exists() and _header(published).get('task_id') == task_id:
        raise FileExistsError('PUBLISHED_INPUT_IMMUTABLE: resume the original task')
    if route.get('recommended_main_profile', 'UNKNOWN') == 'UNKNOWN':
        raise ValueError('MAIN_RECOMMENDATION_REQUIRED')
    scopes = _write_scopes(write_scopes, root)
    folder = root / 'RESULTS' / task_id
    if not folder.resolve().is_relative_to(root):
        raise ValueError('task path escapes checkout')
    skill_links = ', '.join(f'[{s}](../../SKILLS/{s}/SKILL.md)' for s in route['skills'])
    stamp = datetime.now(timezone.utc).isoformat()
    text = (f'# {task_id}\n\n'
            f'recommended_main_profile: {route["recommended_main_profile"]}\n'
            f'recommended_main_model: {route["recommended_main_model"]}\n'
            f'recommended_main_effort: {route["recommended_main_effort"]}\n'
            f'main_recommendation_reason: {route["main_recommendation_reason"]}\n'
            f'- 狀態：待派工；準備完成不代表宿主受理或執行。\n'
            f'- 建立 UTC：{stamp}\n'
            f'- 目的：{objective}\n'
            f'- 完成標準／交付：{deliverable}\n'
            f'- 主要執行者（待宿主受理）：{agent}\n'
            f'- 寫入範圍：{", ".join(scopes)}\n'
            f'- 請求模型／推理：{route["requested_model"]} / {route["requested_reasoning"]}\n'
            f'- 選路原因：{route.get("reason") or "依明示work_class的唯一設定"}\n'
            f'- 實際宿主模型：尚未觀測。\n'
            f'- Skills：{skill_links}\n'
            f'- Jev：{json.dumps(route["jev"], ensure_ascii=False)}\n\n'
            '## 輸入與复用\n\n' + ''.join(f'- {item}\n' for item in inputs) +
            '\n讀取唯讀來源與指定輸入；共用資料／回測只指定一位計算者。\n\n'
            '## 步驟與必要檢查\n\n'
            '- [ ] 主 Agent 核任务範圍、复用證據與必要檢查，再透過宿主 Agent 工具派工。\n'
            '- [ ] 受理後記實際執行者、可觀測 runtime 與並行邊界。\n'
            '- [ ] 執行新差異，保存成果與對應檢查，核交付。\n\n'
            '## 進度與接續\n\n尚未派工；此處更新同一任務，不另建 plan/progress/handoff。\n')
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.mkdir(exist_ok=False)
    record = folder / 'TASK.md'
    with record.open('x', encoding='utf-8', newline='\n') as output:
        output.write(text)
    return record


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kind')
    parser.add_argument('--work-class')
    parser.add_argument('--main-work-class')
    parser.add_argument('--main-reason')
    parser.add_argument('--fix-priority')
    parser.add_argument('--fix-reason')
    parser.add_argument('--governance-impact')
    parser.add_argument('--deep', action='store_true')
    parser.add_argument('--reason')
    parser.add_argument('--profile')
    parser.add_argument('--jev', action='store_true', help='one optional call with environment credentials')
    parser.add_argument('--material-interface-change', action='store_true')
    parser.add_argument('--uncertain-runtime-choice', action='store_true')
    parser.add_argument('--task-id')
    parser.add_argument('--objective', default='')
    parser.add_argument('--deliverable')
    parser.add_argument('--agent')
    parser.add_argument('--write-scope', action='append', default=[])
    parser.add_argument('--input', action='append', default=[])
    parser.add_argument('--publication-check', metavar='NEXT_TASK_ID')
    parser.add_argument('--expected-input-sha')
    parser.add_argument('--expected-state-sha')
    parser.add_argument('--remote-input-sha')
    parser.add_argument('--remote-state-sha')
    parser.add_argument('--user-says-running', action='store_true')
    parser.add_argument('--subtask-spec', type=Path)
    args = parser.parse_args()
    try:
        if args.publication_check:
            result = check_publication(args.publication_check, expected_input_sha=args.expected_input_sha,
                expected_state_sha=args.expected_state_sha, remote_input_sha=args.remote_input_sha,
                remote_state_sha=args.remote_state_sha, user_says_running=args.user_says_running)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return
        if not args.kind:
            raise ValueError('kind or publication-check required')
        route = route_task(args.kind, work_class=args.work_class, main_work_class=args.main_work_class,
                           main_reason=args.main_reason, fix_priority=args.fix_priority, fix_reason=args.fix_reason,
                           governance_impact=args.governance_impact, deep=args.deep, reason=args.reason, profile=args.profile,
                           objective=args.objective, request_jev=args.jev,
                           material_change=args.material_interface_change,
                           uncertain=args.uncertain_runtime_choice, sensitive_inputs=vars(args))
        if args.subtask_spec:
            if args.task_id:
                raise ValueError('subtask belongs in the existing TASK, not a new TASK')
            spec = json.loads(args.subtask_spec.read_text(encoding='utf-8'))
            route['subtask'] = prepare_subtask(spec, dict(route))
        if args.task_id:
            if not args.deliverable or not args.agent:
                raise ValueError('task preparation requires deliverable and agent')
            record = prepare_task(args.task_id, args.objective, args.deliverable, args.agent,
                                  args.write_scope, route, inputs=args.input)
            route['task_record'] = record.relative_to(ROOT).as_posix()
        print(json.dumps(route, ensure_ascii=False, indent=2))
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
