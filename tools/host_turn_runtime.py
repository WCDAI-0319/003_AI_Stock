"""Read exact-turn model/effort from the local Codex host's own rollout.

Thread records locate the rollout but their model/effort fields are not used.
Only identity, timestamps, selected host fields and byte digests leave this reader.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3


def read_runtime(codex_dir, thread_id, root_turn_id, agent_path=None, host_call_id=None):
    if any(not re.fullmatch(r'[0-9a-f-]{36}', key) for key in (thread_id, root_turn_id)):
        raise ValueError('HOST_TURN_IDENTITY_INVALID')
    if bool(agent_path) != bool(host_call_id) or host_call_id and not re.fullmatch(r'call_[A-Za-z0-9]+',host_call_id):
        raise ValueError('HOST_CHILD_REQUIRES_EXACT_CALL_ID')
    directory = Path(codex_dir).resolve()
    uri = (directory / 'state_5.sqlite').as_uri() + '?mode=ro'
    with sqlite3.connect(uri, uri=True, timeout=5) as database:
        if agent_path:
            rows = database.execute(
                'SELECT t.id,t.rollout_path FROM thread_spawn_edges e JOIN threads t ON t.id=e.child_thread_id '
                'WHERE e.parent_thread_id=? AND t.agent_path=?', (thread_id, agent_path)).fetchall()
            parent = database.execute('SELECT rollout_path FROM threads WHERE id=?',(thread_id,)).fetchone()
        else:
            rows = database.execute('SELECT id,rollout_path FROM threads WHERE id=?', (thread_id,)).fetchall()
    if len(rows) != 1:
        raise ValueError('HOST_THREAD_NOT_UNIQUE')
    resolved_id, location = rows[0]
    sessions = directory / 'sessions'
    def records(location):
        path=Path(location).resolve()
        in_sessions=path.is_relative_to(sessions) or any(ancestor.samefile(sessions) for ancestor in path.parents)
        if not in_sessions or path.suffix!='.jsonl':
            raise ValueError('HOST_ACTIVE_ROLLOUT_UNAVAILABLE')
        with path.open('rb') as stream:
            for number,raw in enumerate(stream,1):
                if not raw.endswith(b'\n'):
                    break
                yield number,raw,json.loads(raw)

    message_digest = None
    if agent_path:
        if not parent:
            raise ValueError('HOST_PARENT_THREAD_NOT_FOUND')
        parent_turn = None
        calls = []
        finished_calls = set()
        for _,_,event in records(parent[0]):
            p = event.get('payload', {})
            if event['type']=='event_msg' and p.get('type')=='task_started':
                parent_turn=p.get('turn_id')
            if event['type']!='response_item' or parent_turn!=root_turn_id or p.get('call_id')!=host_call_id:
                continue
            if p.get('type')=='function_call' and p.get('name')=='followup_task':
                args=json.loads(p['arguments'])
                if args.get('target')==agent_path and isinstance(args.get('message'),str):
                    calls.append(hashlib.sha256(args['message'].encode()).hexdigest())
            elif p.get('type')=='function_call_output':
                finished_calls.add(host_call_id)
        if len(calls)!=1 or host_call_id not in finished_calls:
            raise ValueError('HOST_PARENT_CALL_NOT_BOUND')
        message_digest=calls[0]

    session = None
    starts = {}
    context = {}
    marker_turns = set()
    finished = {}
    active = None
    for number, raw, entry in records(location):
            payload = entry.get('payload', {})
            event = entry.get('type')
            if event == 'session_meta' and payload.get('id') == resolved_id:
                session = payload
            elif event == 'event_msg' and payload.get('type') == 'task_started':
                active = payload.get('turn_id')
                starts[active] = payload.get('root_turn_id')
            elif event == 'event_msg' and payload.get('type') == 'task_complete':
                finished[payload.get('turn_id')] = entry.get('timestamp')
            elif event == 'turn_context':
                key = payload.get('turn_id')
                context.setdefault(key, []).append(dict(model=payload.get('model'), effort=payload.get('effort'),
                    observed_at=entry.get('timestamp'), record_line=number, record_sha256=hashlib.sha256(raw).hexdigest()))
            elif message_digest and active and event=='response_item' and payload.get('type')=='agent_message' and payload.get('recipient')==agent_path:
                parts=(item.get('encrypted_content') or item.get('text') or '' for item in payload.get('content',[]))
                if any(hashlib.sha256(part.encode()).hexdigest()==message_digest for part in parts):
                    marker_turns.add(active)
    if not session or (agent_path and (session.get('parent_thread_id') != thread_id or session.get('agent_path') != agent_path)):
        raise ValueError('HOST_SESSION_IDENTITY_MISMATCH')
    turns = [key for key in marker_turns if starts.get(key) == root_turn_id] if agent_path else [root_turn_id]
    if len(turns) != 1:
        raise ValueError('HOST_CHILD_TURN_NOT_BOUND')
    turn = turns[0]
    records = context.get(turn, [])
    if not records:
        raise ValueError('HOST_TURN_CONTEXT_MISSING')
    values = {(item['model'], item['effort']) for item in records}
    if len(values) != 1:
        raise ValueError('HOST_TURN_CONFIGURATION_CONFLICT')
    latest = records[-1].copy()
    latest['model'] = latest['model'] or 'UNKNOWN'
    latest['effort'] = latest['effort'] or 'UNKNOWN'
    return dict(source='codex_host_rollout_turn_context', thread_id=resolved_id, turn_id=turn,
                root_turn_id=root_turn_id, agent_path=agent_path, completed_at=finished.get(turn),
                rollout=Path(location).name, host_call_id=host_call_id, opaque_message_sha256=message_digest, **latest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--codex-dir',type=Path,default=Path.home()/'.codex')
    parser.add_argument('--thread-id',required=True)
    parser.add_argument('--root-turn-id',required=True)
    parser.add_argument('--agent-path')
    parser.add_argument('--host-call-id')
    options=parser.parse_args()
    try:
        print(json.dumps(read_runtime(**vars(options)),indent=2))
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.error(str(error))
