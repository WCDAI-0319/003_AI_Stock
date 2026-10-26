import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace
import importlib.util
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'CODE'))
import repository_runtime as rt
from continuation_state_20261027 import probe_endpoint,probe_state,p3_endpoint
from continuation_engine_20261027 import continue_account,patched_source
sys.path.insert(0,str(R/'CODE/c1_p3_annual_20261015'))
from alpha_p3 import Controller as P3
spec=importlib.util.spec_from_file_location('continuation_test_probe',R/'CODE/c1_frcs_20261016/rules.py')
rules=importlib.util.module_from_spec(spec);spec.loader.exec_module(rules)


def feature_fixture(events):
    n=len(events);f={k:np.zeros((n,2)) for k in ['r5','r20','r60','ma20','ma60','index']}
    f['ma20'][:]=1;f['ma60'][:]=1;f['index'][:]=1.1
    f.update(market=np.ones(n)*1.1,shadow=np.ones(n),core_ma20=np.ones(n),shadow_r20=np.zeros(n),shadow_r60=np.zeros(n))
    for j,event in enumerate(events):
        if event=='B':f['r20'][j,1]=-.2;f['index'][j,1]=.8
        elif event=='G':f['r5'][j,1]=.1
        elif event=='U':f['r20'][j,1]=np.nan;f['index'][j,1]=np.nan
    return f


class MemoryController:
    def __init__(self):self.good=0
    def decide(self,t,weights,nav,cfg):
        self.good=(self.good+1)%3
        return weights*(.5 if self.good else 1),dict(cfg),dict(signal_index=t-1,counter=self.good)


class ContinuationTests(unittest.TestCase):
    def test_probe_closed_form_against_frozen_state_machine(self):
        for events in ['BGG','BGGUGGG','BGGGGGGGGGGGGGG','BGGGBGGGGNUGGG','GGUUB']:
            with self.subTest(events=events):
                f=feature_fixture(events);base=SimpleNamespace(f=f,e=0,long=np.zeros((len(events),2)),codes=['0050','1001'],decide=lambda t,w,nav,cfg:(np.array(w,float),cfg,{}))
                original=rules.Controller(base,dict(kind='probe',destination='cash'))
                for t in range(len(events)+1):original.decide(t,[0.,.5],1000.,{})
                got=probe_state(f,0,len(events)+1)
                for name in ['restore','confirm','blocked']:np.testing.assert_array_equal(got[name],getattr(original,name))

    def test_p3_ready_pauses_same_high_entry_and_transition_validation(self):
        events=['E','R','R','N','R','E','R','E','R','R'];f=feature_fixture('N'*len(events));ready=np.ones(len(events),bool);ready[3]=False
        for j,e in enumerate(events):
            if e=='E':f['shadow_r60'][j]=-.1
            if e=='R':f['shadow_r20'][j]=.1
        recipe=dict(kind='dynamic',source='core_market',threshold=-.05,high=.75,low=0.,market_gate=True)
        c=P3(f,['0050','1001'],recipe,np.zeros((len(events),2)),ready);fractions=[]
        for t in range(len(events)+1):c.decide(t,[0.,.5],1000.,{});fractions.append(c.current)
        result=p3_endpoint(f,ready,fractions,0,recipe)
        self.assertEqual(result['current'],c.current);self.assertEqual(result['good'],c.good)
        bad=list(fractions);bad[-1]=.123
        with self.assertRaises(ValueError):p3_endpoint(f,ready,bad,0,recipe)

    def test_state_excludes_unconsumed_last_close_and_future(self):
        f=feature_fixture('BGGGB');a=probe_state(f,0,5);f['r20'][-1,1]=999;f['index'][-1,1]=999
        b=probe_state(f,0,5)
        for k in ['restore','confirm','blocked']:np.testing.assert_array_equal(a[k],b[k])
        self.assertEqual(a['last_consumed_signal_index'],3)
        with self.assertRaises(ValueError):probe_endpoint([[False]],[[True]],etf=2)

    @staticmethod
    def fixture():
        dates=np.array(['2025-12-24','2025-12-26','2025-12-29','2025-12-30','2025-12-31','2026-01-02','2026-01-05','2026-01-06'])
        close=np.array([[10.,10.],[10.,11.],[11.,12.],[11.,13.],[12.,14.],[12.,7.],[13.,8.],[14.,9.]])
        panel={k:close.copy() for k in ['open','high','low','close']};panel['high']*=1.01;panel['low']*=.99
        panel.update(dates=dates,codes=np.array(['0050','1001']),volume=np.ones_like(close)*1e8,eligible=np.ones_like(close,bool),actions=np.ones_like(close))
        panel['actions'][5,1]=2
        panel['close'][3,0]=np.nan
        targets=np.tile([.25,.65],(len(dates),1));targets[2:4]=[.65,.25]
        calendar=sorted([*dates,'2025-12-25','2026-01-07','2026-01-08'])
        cfg=dict(max_orders=15,action_budget=8,execution_buy_band=1.1,execution_sell_band=.9,execution_min_error=.001,buy_min_error=.001,sell_min_error=.001,priority='sell_first',quantity_reference='limit',allocation='proportional',cash_mode='none',planned_funding='whole_targets')
        return panel,targets,calendar,cfg

    def split(self,with_controller=False):
        p,w,cal,cfg=self.fixture();split=5;cut={k:v if k=='codes' else v[:split] for k,v in p.items()}
        fullc=MemoryController() if with_controller else None;firstc=MemoryController() if with_controller else None
        whole=rt.simulate(p,w,.0035,cfg,cal,funding='preopen',integer=True,controller=fullc,allow_forward=True)
        prefix=rt.simulate(cut,w[:split],.0035,cfg,cal,funding='preopen',integer=True,controller=firstc)
        keep=copy.deepcopy(prefix);calls=[]
        c=MemoryController() if with_controller else None
        if c is not None:
            c.good=firstc.good;original=c.decide
            def observe(t,*args):calls.append(t);return original(t,*args)
            c.decide=observe
        got=continue_account(p,w,.0035,cfg,cal,prefix,controller=c)
        for key,value in whole.items():
            if key in ['state','metrics']:continue
            if isinstance(value,np.ndarray):np.testing.assert_array_equal(value,got[key])
            else:self.assertEqual(value,got[key],key)
        for key in whole['state']:
            if isinstance(whole['state'][key],np.ndarray):np.testing.assert_array_equal(whole['state'][key],got['state'][key])
            else:self.assertEqual(whole['state'][key],got['state'][key])
        for key in prefix:
            if isinstance(prefix[key],np.ndarray):np.testing.assert_array_equal(prefix[key],keep[key])
        if c is not None:self.assertEqual(c.good,fullc.good);self.assertEqual(calls,[5,6,7])
        self.assertTrue(prefix['state']['pending']);self.assertEqual(got['initial_nav'],1e6)

    def test_split_equality_across_settlement_action_and_stale_mark(self):self.split()
    def test_split_preserves_controller_memory_and_global_indices(self):self.split(True)

    def test_split_with_real_p3_probe_recycle_and_quality_planner(self):
        from strong_recycle_20261026 import StrongRecycleController
        from target_research_20261026 import IntegrationPlanner,frozen_quality
        p,w,cal,cfg=self.fixture();n=len(p['dates']);split=5;f=feature_fixture('BGGUGGGG');f['shadow_r60'][:]=-.1;f['shadow_r20'][1:]=.1
        ready=np.ones(n,bool);ready[2]=False;recipe=dict(kind='dynamic',source='core_market',threshold=-.05,high=.75,low=0.,market_gate=True,long=dict(power=1.25))
        stock=np.ones((n,2),np.uint8);stock[:,0]=0
        def factory(prefix=None):
            base=P3(f,p['codes'],recipe,np.tile([.15,.85],(n,1)),ready);probe=rules.Controller(base,dict(kind='probe',destination='cash'))
            ctrl=StrongRecycleController(probe,stock,np.ones(n,bool),0)
            plan=frozen_quality(True)(IntegrationPlanner(p['codes'],dict(exit_first=True,exit_band=1.,stable_gate=.05),'ranked_cash',dict(kind='ticket_quota',sell_tickets=6)),stock,p['dates'],first_only=True)
            if prefix is not None:
                state=probe_state(f,0,len(prefix['dates']));base_state=p3_endpoint(f,ready,[r['long_fraction'] for r in prefix['risk']],0,recipe)
                base.current=base_state['current'];base.good=base_state['good']
                for key in ['restore','confirm','blocked']:setattr(probe,key,state[key].copy())
            return ctrl,plan
        wholec,wholep=factory();whole=rt.simulate(p,w,.0035,cfg,cal,funding='preopen',controller=wholec,planner=wholep,allow_forward=True)
        firstc,firstp=factory();cut={k:v if k=='codes' else v[:split] for k,v in p.items()};prefix=rt.simulate(cut,w[:split],.0035,cfg,cal,funding='preopen',controller=firstc,planner=firstp)
        ctrl,plan=factory(prefix);certificate=dict(prefix_rows=split,p3=dict(current=ctrl.original.base.current,good=ctrl.original.base.good),**{k:getattr(ctrl.original,k).copy() for k in ['restore','confirm','blocked']})
        plan.original.modes.add('aged_exit')
        with self.assertRaises(ValueError):continue_account(p,w,.0035,cfg,cal,prefix,controller=ctrl,planner=plan,state_certificate=certificate)
        plan.original.modes.remove('aged_exit')
        bad=dict(certificate,p3=dict(current=ctrl.original.base.current,good=999))
        with self.assertRaises(ValueError):continue_account(p,w,.0035,cfg,cal,prefix,controller=ctrl,planner=plan,state_certificate=bad)
        got=continue_account(p,w,.0035,cfg,cal,prefix,controller=ctrl,planner=plan,state_certificate=certificate)
        for key in ['nav','cash','bank_cash','fees','orders','fills','settlements','risk','stock_contribution']:
            if isinstance(whole[key],np.ndarray):np.testing.assert_array_equal(whole[key],got[key])
            else:self.assertEqual(whole[key],got[key],key)
        for key in ['restore','confirm','blocked']:np.testing.assert_array_equal(getattr(wholec.original,key),getattr(ctrl.original,key))
        self.assertEqual(wholec.original.base.current,ctrl.original.base.current);self.assertEqual(wholec.original.base.good,ctrl.original.base.good)

    def test_adapter_rejects_axis_state_and_fee_tampering(self):
        p,w,cal,cfg=self.fixture();cut={k:v if k=='codes' else v[:5] for k,v in p.items()};prefix=rt.simulate(cut,w[:5],.0035,cfg,cal,funding='preopen')
        bad=copy.deepcopy(prefix);bad['state']['economic_cash']+=1
        with self.assertRaises(ValueError):continue_account(p,w,.0035,cfg,cal,bad)
        wrong=copy.deepcopy(p);wrong['dates'][4]='2025-12-28'
        with self.assertRaises(ValueError):continue_account(wrong,w,.0035,cfg,cal,prefix)
        with self.assertRaises(ValueError):continue_account(p,w,.001,cfg,cal,prefix)

    def test_runtime_global_substitution_is_rejected(self):
        namespace=rt.simulate.__globals__;original=namespace['execute_batch']
        try:
            namespace['execute_batch']=lambda *args:[]
            with self.assertRaises(ValueError):patched_source()
        finally:namespace['execute_batch']=original


if __name__=='__main__':unittest.main()
