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


def read_runtime(codex_dir, thread_id, root_turn_id, agent_path=None, marker=None):
    if any(not re.fullmatch(r'[0-9a-f-]{36}', key) for key in (thread_id, root_turn_id)):
        raise ValueError('HOST_TURN_IDENTITY_INVALID')
    if bool(agent_path) != bool(marker) or marker and not re.fullmatch(r'[0-9a-f]{64}', marker):
        raise ValueError('HOST_CHILD_REQUIRES_EXACT_CALL_MARKER')
    directory = Path(codex_dir).resolve()
    uri = (directory / 'state_5.sqlite').as_uri() + '?mode=ro'
    with sqlite3.connect(uri, uri=True, timeout=5) as database:
        if agent_path:
            rows = database.execute(
                'SELECT t.id,t.rollout_path FROM thread_spawn_edges e JOIN threads t ON t.id=e.child_thread_id '
                'WHERE e.parent_thread_id=? AND t.agent_path=?', (thread_id, agent_path)).fetchall()
        else:
            rows = database.execute('SELECT id,rollout_path FROM threads WHERE id=?', (thread_id,)).fetchall()
    if len(rows) != 1:
        raise ValueError('HOST_THREAD_NOT_UNIQUE')
    resolved_id, location = rows[0]
    path = Path(location).resolve()
    sessions = directory / 'sessions'
    in_sessions = path.is_relative_to(sessions) or any(parent.samefile(sessions) for parent in path.parents)
    if not in_sessions or path.suffix != '.jsonl':
        raise ValueError('HOST_ACTIVE_ROLLOUT_UNAVAILABLE')

    session = None
    starts = {}
    context = {}
    marker_turns = set()
    finished = {}
    active = None
    with path.open('rb') as rollout:
        for number, raw in enumerate(rollout, 1):
            if not raw.endswith(b'\n'):
                break  # live writer has not finished the last record
            entry = json.loads(raw)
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
            elif marker and active and event == 'response_item' and payload.get('type') in ('agent_message', 'message'):
                if marker.encode() in raw:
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
                rollout=path.name, **latest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--codex-dir',type=Path,default=Path.home()/'.codex')
    parser.add_argument('--thread-id',required=True)
    parser.add_argument('--root-turn-id',required=True)
    parser.add_argument('--agent-path')
    parser.add_argument('--marker')
    options=parser.parse_args()
    try:
        print(json.dumps(read_runtime(**vars(options)),indent=2))
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.error(str(error))
