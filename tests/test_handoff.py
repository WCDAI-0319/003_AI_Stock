"""Published-input and host handoff boundaries; temp files, no network/agents."""
import hashlib,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import dispatch as d

def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
class HandoffTests(unittest.TestCase):
    def api(self,name):
        self.assertTrue(callable(getattr(d,name,None)),name+' missing');return getattr(d,name)
    def fixture(self,root,status='PUBLISHED_NOT_ADMITTED',stopped=False):
        c=root/'CENTRAL';c.mkdir();inp=b'# task\ntask_id: old-task\nstatus: PUBLISHED_NOT_ADMITTED\n';state=f'# state\ntask_id: old-task\nstatus: {status}\ninput_blob_sha: {blob(inp)}\nnative_codex_started: false\ncompletion_sha: '+('a'*40)+'\n'
        (c/'CODEX_INPUT.md').write_bytes(inp);(c/'CODEX_JOB_STATE.md').write_text(state,encoding='utf-8');t=root/'RESULTS/old-task';t.mkdir(parents=True);(t/'TASK.md').write_text(f'# old-task\nstatus: {status}\nwriter_stopped: {str(stopped).lower()}\ncompletion_sha: '+('a'*40)+'\n',encoding='utf-8')
        return dict(expected_input_sha=blob(inp),expected_state_sha=blob((c/'CODEX_JOB_STATE.md').read_bytes()),remote_input_sha=blob(inp),remote_state_sha=blob((c/'CODEX_JOB_STATE.md').read_bytes()))
    def spec(self):return dict(task_id='current-task',subtask_id='bounded-review',role='read_only_reviewer',objective='Review protected publication boundaries',read_scopes=['tools/dispatch.py','CENTRAL/DISPATCH_CONTRACT.md'],write_scopes=[],dependencies=['writer_patch_complete'],completed_dependencies=['writer_patch_complete'],parallel_independent=True,current_main_profile='SOL62_HIGH',deliverable='findings with file/line or no findings',completion_criteria=['No writes','Check published input and receipt boundaries'],decomposition_reason='independent small code review, no shared data reread',reuse='no suitable existing agent observable',expected_wall_seconds='UNKNOWN',expected_tokens='UNKNOWN')
    def test_prepare_task_rejects_published_id_without_existing_task(self):
        with tempfile.TemporaryDirectory() as x:
            r=Path(x);(r/'CENTRAL').mkdir();(r/'CENTRAL/CODEX_INPUT.md').write_text('task_id: published-task\nstatus: PUBLISHED_NOT_ADMITTED\n')
            with self.assertRaises(FileExistsError):d.prepare_task('published-task','x','y','/root/a',['tools/new.py'],d.route_task('code',work_class='L3',main_work_class='L3',main_reason='parent integration'),root=r)
    def test_published_unadmitted_is_immutable_and_writes_nothing(self):
        fn=self.api('check_publication')
        with tempfile.TemporaryDirectory() as x:
            r=Path(x);args=self.fixture(r);before=(r/'CENTRAL/CODEX_INPUT.md').read_bytes()
            with self.assertRaisesRegex(ValueError,'PUBLISHED_INPUT_IMMUTABLE'):fn('next-task',root=r,**args)
            self.assertEqual(before,(r/'CENTRAL/CODEX_INPUT.md').read_bytes())
    def test_running_interrupted_unknown_refuse_publication(self):
        fn=self.api('check_publication')
        for state in ['RUNNING','INTERRUPTED','UNKNOWN']:
            with tempfile.TemporaryDirectory() as x:
                r=Path(x);args=self.fixture(r,state)
                with self.assertRaises(ValueError):fn('next-task',root=r,**args)
    def test_user_running_report_overrides_terminal_snapshot(self):
        fn=self.api('check_publication')
        with tempfile.TemporaryDirectory() as x:
            r=Path(x);args=self.fixture(r,'COMPLETE',True)
            with self.assertRaisesRegex(ValueError,'WRITER_REPORTED_RUNNING'):fn('next-task',root=r,user_says_running=True,**args)
    def test_hash_changes_and_unsynchronized_remote_fail_closed(self):
        fn=self.api('check_publication')
        for key in ['expected_input_sha','expected_state_sha','remote_input_sha','remote_state_sha']:
            with tempfile.TemporaryDirectory() as x:
                r=Path(x);args=self.fixture(r,'COMPLETE',True);args[key]='b'*40
                with self.assertRaises(ValueError):fn('next-task',root=r,**args)
    def test_next_task_requires_terminal_and_stopped_evidence(self):
        fn=self.api('check_publication')
        with tempfile.TemporaryDirectory() as x:
            r=Path(x);args=self.fixture(r,'COMPLETE',False)
            with self.assertRaisesRegex(ValueError,'STOP_EVIDENCE_REQUIRED'):fn('next-task',root=r,**args)
            p=r/'RESULTS/old-task/TASK.md';p.write_text(p.read_text().replace('writer_stopped: false','writer_stopped: true'))
            with self.assertRaisesRegex(ValueError,'ROADMAP_ALIGNMENT_FIELDS_REQUIRED'):fn('next-task',root=r,**args)
            draft = r/'RESULTS/next-task/TASK.md'
            draft.parent.mkdir()
            draft.write_text('# next-task\n- 預計交付：可核驗報告\n- Roadmap 對應：\n',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'ROADMAP_ALIGNMENT_FIELDS_REQUIRED'):fn('next-task',root=r,**args)
            draft.write_text('# next-task\n- 預計交付：可核驗報告\n- Roadmap 對應：C1-LIVE.1／公司行動入帳\n',encoding='utf-8')
            result=fn('next-task',root=r,**args);self.assertEqual(result['status'],'READY_FOR_CONDITIONAL_PUBLICATION');self.assertFalse(result['published'])
            self.assertEqual(result['roadmap_alignment_review'],'PUBLISHER_REQUIRED')
            with self.assertRaisesRegex(ValueError,'PUBLISHED_INPUT_IMMUTABLE'):fn('old-task',root=r,**args)
    def test_header_identity_mismatch_is_not_terminal_evidence(self):
        fn=self.api('check_publication')
        with tempfile.TemporaryDirectory() as x:
            r=Path(x);args=self.fixture(r,'COMPLETE',True);p=r/'CENTRAL/CODEX_JOB_STATE.md';p.write_text(p.read_text().replace('old-task','foreign-task'));args['expected_state_sha']=args['remote_state_sha']=blob(p.read_bytes())
            with self.assertRaisesRegex(ValueError,'STATE_IDENTITY_MISMATCH'):fn('next-task',root=r,**args)
    def test_subtask_packet_keeps_scope_route_and_native_evidence_separate(self):
        fn=self.api('prepare_subtask');p=fn(self.spec(),d.route_task('code',work_class='L3',main_work_class='L3',main_reason='parent integration'));self.assertEqual(p['role'],'read_only_reviewer');self.assertEqual(p['route']['requested_model'],'gpt-6.2-sol');self.assertFalse(p['native_work_started']);self.assertEqual(p['observed_model'],'UNKNOWN')
        for change in [{'write_scopes':['tools/dispatch.py']},{'read_scopes':['../outside']},{'completion_criteria':[]}]:
            with self.assertRaises(ValueError):fn(dict(self.spec(),**change),d.route_task('code',work_class='L3',main_work_class='L3',main_reason='parent integration'))
    def test_native_receipt_must_match_packet_and_complete_work(self):
        make=self.api('prepare_subtask');finish=self.api('integrate_subtask');p=make(self.spec(),d.route_task('code',work_class='L3',main_work_class='L3',main_reason='parent integration'))
        receipt=dict(task_id=p['task_id'],subtask_id=p['subtask_id'],packet_sha256=p['packet_sha256'],agent_id='/root/review',native_tool='collaboration.spawn_agent',status='accepted',report='')
        pending=finish(p,receipt);self.assertFalse(pending['completed']);self.assertEqual(pending['observed_model'],'UNKNOWN')
        done=finish(p,dict(receipt,status='completed',report='No findings.'));self.assertTrue(done['completed']);self.assertTrue(done['native_work_started']);self.assertEqual(done['observed_model'],'UNKNOWN')
        with self.assertRaises(ValueError):finish(p,dict(receipt,packet_sha256='wrong'))

    def test_native_start_remains_observed_before_completion_or_after_failure(self):
        packet=d.prepare_subtask(self.spec(),d.route_task('code',work_class='L3',main_work_class='L3',main_reason='parent integration'))
        receipt=dict(task_id=packet['task_id'],subtask_id=packet['subtask_id'],packet_sha256=packet['packet_sha256'],agent_id='/root/review',native_tool='collaboration.spawn_agent',report='')
        running=d.integrate_subtask(packet,dict(receipt,status='running',native_work_started=True))
        failed=d.integrate_subtask(packet,dict(receipt,status='failed',native_work_started=True,report='Tool failed after starting review'))
        for result in [running,failed]:
            self.assertTrue(result['native_work_started'])
            self.assertFalse(result['completed'])
            self.assertEqual(result['observed_model'],'UNKNOWN')
    def test_mutated_packet_cannot_reuse_the_original_digest(self):
        packet=d.prepare_subtask(self.spec(),d.route_task('code',work_class='L3',main_work_class='L3',main_reason='parent integration'))
        receipt=dict(task_id=packet['task_id'],subtask_id=packet['subtask_id'],packet_sha256=packet['packet_sha256'],agent_id='/root/review',native_tool='collaboration.spawn_agent',status='completed',report='No findings')
        for key,value in [('read_scopes',['AGENTS.md']),('route',dict(packet['route'],requested_model='different-model'))]:
            with self.assertRaisesRegex(ValueError,'SUBTASK_PACKET_CHANGED'):
                d.integrate_subtask(dict(packet,**{key:value}),receipt)
