import hashlib,json,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
import repository_runtime as runtime
from repository_runtime import anchor_index,output_path,validate_targets,trim_year

class RuntimeBoundaries(unittest.TestCase):
    def test_explicit_start_needs_previous_quote(self):
        for requested in ['2025-12-30','2025-12-31']:
            with self.assertRaisesRegex(ValueError,'previous quote'):anchor_index(['2025-12-31','2026-01-02'],requested)
    def test_start_after_cutoff_rejected(self):
        with self.assertRaisesRegex(ValueError,'cutoff'):anchor_index(['2026-10-09','2026-10-12'],'2026-10-13')
    def test_first_requested_session_retains_quote_anchor(self):
        self.assertEqual(anchor_index(['2025-12-31','2026-01-02','2026-01-05'],'2026-01-02'),0)
    def test_holiday_uses_next_trade_and_its_prior_anchor(self):
        self.assertEqual(anchor_index(['2025-12-31','2026-01-02','2026-01-05'],'2026-01-03'),1)
    def test_unsorted_dates_rejected(self):
        with self.assertRaisesRegex(ValueError,'increasing'):anchor_index(['2026-10-12','2026-10-09'],None)
    def test_output_name_cannot_escape_local_output_root(self):
        with tempfile.TemporaryDirectory() as root:
            for name in ['../Initial_Files','..','C:/outside','nested/entry']:
                with self.assertRaises(ValueError):output_path(Path(root),name)
    def test_output_existing_wallet_not_overwritten(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root)/'existing').mkdir()
            with self.assertRaises(FileExistsError):output_path(Path(root),'existing')
    def test_long_only_target_shape_and_budget(self):
        panel={'close':np.ones((2,2))}
        validate_targets(panel,np.array([[.2,.8],[.5,.4]]))
        for w in [np.ones((1,2)),np.array([[.7,.8],[.5,.5]]),np.array([[np.nan,0],[0,0]]),np.array([[-.2,1.],[0,0]])]:
            with self.assertRaises(ValueError):validate_targets(panel,w)
    def test_forward_metrics_exclude_empty_quote_anchor(self):
        r={'dates':np.array(['2025-12-31','2026-01-02','2026-01-05']), 'nav':np.array([1e6,1.1e6,1.21e6]),'risk':[],
           'initial_nav':1e6,'cash':np.array([1e6,0,0])}
        trimmed=trim_year(r)
        self.assertEqual(len(trimmed['nav']),2);self.assertEqual(trimmed['metrics']['elapsed_calendar_days'],5)
        self.assertAlmostEqual(trimmed['metrics']['total_return'],.21)
    def fixture(self,root,bind=True):
        source=root/'inputs';source.mkdir();repo=root/'repo';(repo/'DATA').mkdir(parents=True)
        p=dict(dates=np.array(['2017-01-03','2017-01-04']),codes=np.array(['0050','1234']),close=np.ones((2,2)))
        np.savez(source/'panel.npz',**p)
        targets=dict(targets=np.array([[.2,.8],[.3,.7]]))
        if bind:targets.update(dates=p['dates'],codes=p['codes'])
        np.savez(source/'targets.npz',**targets)
        (source/'calendar.json').write_text(json.dumps({'dates':['2017-01-03','2017-01-04','2017-01-05','2017-01-06']}),encoding='utf-8')
        registry=dict(assets={k:dict(relative_path=n,sha256=runtime.sha(source/n)) for k,n in [('historical_panel','panel.npz'),('historical_targets','targets.npz')]},historical_cutoff='2017-01-04',
             calendars={'historical':dict(external_relative_path='calendar.json',sha256=runtime.sha(source/'calendar.json'))})
        path=root/'registry.json';path.write_text(json.dumps(registry),encoding='utf-8')
        (repo/'DATA/SOURCE_MANIFEST.json').write_text('{}',encoding='utf-8')
        return repo,source,path,registry
    def test_calendar_identity_is_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            repo,source,registry,_=self.fixture(Path(d))
            with patch.object(runtime,'ROOT',repo):loaded=runtime.load_inputs('historical',source,registry)
            self.assertEqual(loaded[5]['calendar'],runtime.sha(source/'calendar.json'))
    def test_changed_calendar_rejects_old_identity(self):
        with tempfile.TemporaryDirectory() as d:
            repo,source,registry,_=self.fixture(Path(d))
            (source/'calendar.json').write_text('{"dates":["2017-01-03"]}',encoding='utf-8')
            with patch.object(runtime,'ROOT',repo),self.assertRaisesRegex(ValueError,'calendar SHA'):
                runtime.load_inputs('historical',source,registry)
    def test_new_target_input_requires_explicit_date_code_binding(self):
        with tempfile.TemporaryDirectory() as d:
            repo,source,registry,_=self.fixture(Path(d),bind=False)
            with patch.object(runtime,'ROOT',repo),self.assertRaisesRegex(ValueError,'dates/codes'):
                runtime.load_inputs('historical',source,registry)
    def test_new_target_date_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            repo,source,registry,spec=self.fixture(Path(d))
            np.savez(source/'targets.npz',targets=np.array([[.2,.8],[.3,.7]]),dates=np.array(['2017-01-04','2017-01-05']),codes=np.array(['0050','1234']))
            spec['assets']['historical_targets']['sha256']=runtime.sha(source/'targets.npz');registry.write_text(json.dumps(spec),encoding='utf-8')
            with patch.object(runtime,'ROOT',repo),self.assertRaisesRegex(ValueError,'target dates'):
                runtime.load_inputs('historical',source,registry)

if __name__=='__main__':unittest.main()
