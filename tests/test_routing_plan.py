"""Unique work classes and dependency-aware native planning; no live calls."""
import copy,inspect,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import dispatch as d

class RoutingPlanTests(unittest.TestCase):
    def route(self,kind='code',work_class='L2',**kwargs):
        self.assertIn('work_class',inspect.signature(d.route_task).parameters,'explicit class API missing')
        return d.route_task(kind,work_class=work_class,main_work_class='L3',main_reason='parent owns authorization integration',**kwargs)
    def spec(self,**extra):
        value=dict(task_id='routing-task',subtask_id='reference-inventory',role='read_only_reviewer',objective='Locate references',read_scopes=['AGENTS.md','README.md','AGENTS.md'],write_scopes=[],dependencies=[],completed_dependencies=[],parallel_independent=False,current_main_profile='SOL_HIGH',deliverable='exact matching lines',completion_criteria=['Return matching lines only'],decomposition_reason='different requested class',reuse='checked existing agent',expected_tokens='UNKNOWN',expected_wall_seconds=120)
        value.update(extra);return value
    def test_each_class_has_exactly_one_runtime_and_kind_only_selects_skills(self):
        expected={'L1':('LUNA_HIGH','gpt-6-luna','high',True),'L2':('SOL_MEDIUM','gpt-6.1-sol','medium',True),'L3':('SOL_HIGH','gpt-6.1-sol','high',True),'L4':('SOL_XHIGH','gpt-6.1-sol','xhigh',True),'L5':('ASTRA_MEDIUM','gpt-6-astra','medium',True),'L6':('ASTRA_XHIGH','gpt-6-astra','xhigh',False)}
        for cls,want in expected.items():
            with self.subTest(cls=cls):
                route=self.route(work_class=cls,reason='specific located complexity or design tradeoff')
                self.assertEqual((route['profile'],route['requested_model'],route['requested_reasoning'],route['automatic']),want)
                self.assertEqual(route['eligible_profiles'],[want[0]])
        for kind in ['code','research','validate']:
            self.assertEqual(self.route(kind,'L2')['profile'],'SOL_MEDIUM')
    def test_missing_unknown_and_conflicting_class_do_not_default_or_override(self):
        self.assertIn('work_class',inspect.signature(d.route_task).parameters)
        for kwargs in [{},{'work_class':'unknown'},{'work_class':['L2','L3']},{'work_class':'L2','profile':'SOL_HIGH'},{'work_class':'L3','profile':'ASTRA_XHIGH'},{'work_class':'L3','deep':True,'reason':'unsupported escalation'}]:
            with self.assertRaises(ValueError):d.route_task('code',**kwargs)
        for cls in ['L4','L5']:
            with self.assertRaises(ValueError):self.route(work_class=cls)
    def test_priority_independent_of_difficulty_and_doc_semantics_not_extension(self):
        for priority in ['必修','順手修']:
            route=self.route(work_class='L1',reason='literal typo replacement only',fix_priority=priority,fix_reason='same approved scope',governance_impact='format')
            self.assertEqual(route['profile'],'LUNA_HIGH')
        with self.assertRaises(ValueError):self.route(work_class='L1',fix_priority='必修',fix_reason='auth rule in AGENTS.md',governance_impact='boundary')
        with self.assertRaises(ValueError):self.route(work_class='L3',governance_impact='boundary')
        boundary=self.route(work_class='L3',reason='auth rule changed in markdown',fix_priority='必修',fix_reason='user requested permission boundary',governance_impact='boundary')
        self.assertEqual(boundary['profile'],'SOL_HIGH')
    def test_main_recommendation_and_subtask_target_are_independent(self):
        route=self.route(work_class='L1')
        self.assertEqual(route['recommended_main_profile'],'SOL_HIGH')
        self.assertEqual(route['profile'],'LUNA_HIGH')
        self.assertIsNone(route['observed_runtime'])
        self.assertFalse(route['native_work_started'])
    def test_astra_medium_automatic_but_xhigh_stays_sealed(self):
        self.assertTrue(self.route(work_class='L5',reason='unresolved design choices')['execution_allowed'])
        route=self.route(work_class='L6',reason='cross-layer problem still unresolved',request_jev=True)
        self.assertTrue(route['requires_user_decision']);self.assertFalse(route['execution_allowed'])
        with self.assertRaises(ValueError):d.prepare_subtask(self.spec(),route)
    def test_unique_route_never_constructs_jev_even_for_material_change(self):
        with patch('dispatch.JevAdapter') as factory:
            for cls in ['L1','L2','L3','L4','L5']:
                route=self.route(work_class=cls,reason='explicit mapped work',request_jev=True,material_change=True)
                self.assertEqual(route['jev']['reason'],'UNIQUE_ROUTE')
            factory.assert_not_called()
    def test_either_parallel_or_different_profile_requires_dispatch(self):
        different=d.prepare_subtask(self.spec(),self.route(work_class='L1'))
        parallel=d.prepare_subtask(self.spec(parallel_independent=True),self.route(work_class='L3'))
        neither=d.prepare_subtask(self.spec(),self.route(work_class='L3'))
        self.assertTrue(different['dispatch_required']);self.assertEqual(different['schedule'],'sequential')
        self.assertTrue(parallel['dispatch_required']);self.assertEqual(parallel['schedule'],'parallel')
        self.assertFalse(neither['dispatch_required'])
    def test_dependencies_and_scope_conflict_do_not_create_false_parallelism(self):
        packet=d.prepare_subtask(self.spec(parallel_independent=True,dependencies=['patch'],completed_dependencies=[]),self.route(work_class='L1'))
        self.assertTrue(packet['dispatch_required']);self.assertFalse(packet['ready_to_dispatch']);self.assertEqual(packet['schedule'],'after_dependencies')
        inline_wait=d.prepare_subtask(self.spec(dependencies=['patch'],completed_dependencies=[]),self.route(work_class='L3'))
        self.assertFalse(inline_wait['dispatch_required']);self.assertFalse(inline_wait['ready_to_dispatch']);self.assertEqual(inline_wait['schedule'],'after_dependencies')
        conflict=self.spec(role='writer',write_scopes=['tools/new.py'],active_write_scopes=['tools'],parallel_independent=True)
        packet=d.prepare_subtask(conflict,self.route(work_class='L2'))
        self.assertTrue(packet['dispatch_required']);self.assertFalse(packet['ready_to_dispatch']);self.assertEqual(packet['schedule'],'blocked_scope_conflict')
    def test_reuse_profile_mismatch_is_explicit_and_read_batch_is_deduplicated(self):
        agent=dict(agent_id='/root/old',status='completed',saved=True,context_fit=True,requested_profile='SOL_HIGH',can_reconfigure=False)
        packet=d.prepare_subtask(self.spec(existing_agent=agent),self.route(work_class='L1'))
        self.assertEqual(packet['reuse_decision'],'new_agent_required')
        self.assertEqual(packet['read_scopes'],['AGENTS.md','README.md'])
        same=d.prepare_subtask(self.spec(existing_agent=agent,parallel_independent=True),self.route(work_class='L3'))
        self.assertEqual(same['reuse_decision'],'reuse_requested_configuration')
        self.assertEqual(same['observed_model'],'UNKNOWN')
    def test_prepare_requires_parent_recommendation_and_records_it(self):
        import tempfile
        route=self.route(work_class='L2')
        with tempfile.TemporaryDirectory() as temp:
            result=d.prepare_task('future-task','new task','report','/root', ['tools/new.py'],route,root=Path(temp))
            self.assertIn('recommended_main_profile: SOL_HIGH',result.read_text(encoding='utf-8'))
    def test_historical_packet_receipt_keeps_original_model_semantics(self):
        folder=ROOT/'RESULTS/governance-routing-handoff-20261016'
        packet=json.loads((folder/'HELPER_ROUTE.json').read_text(encoding='utf-8'))['subtask']
        receipt=json.loads((folder/'NATIVE_REVIEW.json').read_text(encoding='utf-8'))['receipt']
        before=copy.deepcopy(packet);result=d.integrate_subtask(packet,receipt)
        self.assertTrue(result['completed']);self.assertEqual(packet,before)
        self.assertEqual(packet['route']['requested_model'],'gpt-6.1-sol');self.assertEqual(result['observed_model'],'UNKNOWN')
