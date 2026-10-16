"""Select a requested runtime and prepare one task. Native Agent dispatch is host-owned."""
from __future__ import annotations

import argparse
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


def route_task(kind, *, deep=False, reason=None, profile=None, adviser=None, objective='',
               request_jev=False, material_change=False, uncertain=False, sensitive_inputs=None):
    reject_credentials({'objective': objective, 'reason': reason})
    runtimes, policy = _policies()
    if kind not in policy['tasks']:
        raise ValueError('unknown task kind')
    task = policy['tasks'][kind]
    eligible = list(task['eligible'])
    selected = task['default']
    if deep:
        if not reason or not reason.strip() or 'deep' not in task:
            raise ValueError('deep routing requires a supported kind and a reason')
        selected = task['deep']
        eligible = [selected]
    if profile is not None:
        if profile not in runtimes['profiles']:
            raise ValueError('unknown runtime profile')
        if runtimes['profiles'][profile]['automatic'] and profile not in eligible:
            raise ValueError('profile is below task floor or outside eligible routing')
        selected = profile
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
    scopes = _write_scopes(write_scopes, root)
    folder = root / 'RESULTS' / task_id
    if not folder.resolve().is_relative_to(root):
        raise ValueError('task path escapes checkout')
    skill_links = ', '.join(f'[{s}](../../SKILLS/{s}/SKILL.md)' for s in route['skills'])
    stamp = datetime.now(timezone.utc).isoformat()
    text = (f'# {task_id}\n\n'
            f'- 狀態：待派工；準備完成不代表宿主受理或執行。\n'
            f'- 建立 UTC：{stamp}\n'
            f'- 目的：{objective}\n'
            f'- 完成標準／交付：{deliverable}\n'
            f'- 主要執行者（待宿主受理）：{agent}\n'
            f'- 寫入範圍：{", ".join(scopes)}\n'
            f'- 請求模型／推理：{route["requested_model"]} / {route["requested_reasoning"]}\n'
            f'- 選路原因：{route.get("reason") or "依任務類別的確定性設定"}\n'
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
    parser.add_argument('--kind', required=True)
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
    args = parser.parse_args()
    try:
        route = route_task(args.kind, deep=args.deep, reason=args.reason, profile=args.profile,
                           objective=args.objective, request_jev=args.jev,
                           material_change=args.material_interface_change,
                           uncertain=args.uncertain_runtime_choice, sensitive_inputs=vars(args))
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
