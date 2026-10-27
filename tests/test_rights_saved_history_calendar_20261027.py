import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))


class SavedHistoryCalendarTests(unittest.TestCase):
    def setUp(self):
        import rights_saved_history_calendar_20261027
        self.parse=rights_saved_history_calendar_20261027.parse_saved_history_calendar
        self.table=dict(stat='OK',title='2017/01/01 ~ 2017/12/31 Reference Price Calculation for Ex-right/Ex-dividend Stocks',
                        fields=['Date','Security Code','Closing Price before Ex-right/Ex-dividend',
                                'Ex-right/Ex-dividend Reference Price','Limit Up','Limit Down',
                                'Opening Reference Price','Ex-dividend Reference Price'],
                        strDate='20170101',endDate='20171231',
                        data=[['2017/03/20','6235','88','85','99','77','85','85']])

    def run_parse(self, table=None, **changes):
        body=json.dumps(table or self.table).encode()
        manifest=dict(source_url='https://www.twse.com.tw/rwd/en/exRight/TWT49U?response=json&startDate=20170101&endDate=20171231',
                      source_sha256=hashlib.sha256(body).hexdigest(),hash_basis='raw_http_response_bytes',
                      period_start='2017-01-01',period_end='2017-12-31',row_count=len((table or self.table)['data']),
                      pit_status='PIT_PROXY_RESEARCH_ONLY',retrieved_at='2026-09-09T14:20:00+08:00')
        manifest.update(changes)
        return self.parse(body,manifest,{('6235','2017-03-20')})

    def test_actual_date_column_only_and_proxy_label_preserved(self):
        row=self.run_parse()[0]
        self.assertEqual(row['fields'],{'real_ex_date':'2017-03-20'})
        self.assertEqual(row['source_pit_status'],'PIT_PROXY_RESEARCH_ONLY')
        self.assertFalse(row['independent_corroboration'])

    def test_other_dates_are_excluded_without_nearest_join(self):
        table=copy.deepcopy(self.table);table['data'][0][0]='2017/03/21'
        self.assertEqual(self.run_parse(table),[])

    def test_hash_url_and_manifest_period_must_match(self):
        for change in [dict(source_sha256='0'*64),dict(hash_basis='reserialized'),
                       dict(source_url='https://example.org/exRight/TWT49U'),
                       dict(period_start='2016-01-01'),dict(row_count=2)]:
            with self.subTest(change=change),self.assertRaises(ValueError):self.run_parse(**change)

    def test_table_role_and_field_roles_cannot_be_swapped(self):
        for key,value in [('title','other table'),('stat','NO_DATA'),('fields',['Security Code','Date'])]:
            table=copy.deepcopy(self.table);table[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):self.run_parse(table)

    def test_invalid_or_outside_period_dates_fail(self):
        for value in ['2017/02/30','2018/03/20','2017-03-20']:
            table=copy.deepcopy(self.table);table['data'][0][0]=value
            with self.subTest(value=value),self.assertRaises(ValueError):self.run_parse(table)

    def test_bad_code_and_row_shape_fail(self):
        for row in [['2017/03/20','6235'],['2017/03/20',6235,'88','85','99','77','85','85']]:
            table=copy.deepcopy(self.table);table['data']=[row]
            with self.assertRaises(ValueError):self.run_parse(table)

    def test_duplicates_preserved_and_input_not_mutated(self):
        table=copy.deepcopy(self.table);table['data'].append(table['data'][0].copy());before=copy.deepcopy(table)
        rows=self.run_parse(table);self.assertEqual([r['source_row_index'] for r in rows],[0,1]);self.assertEqual(table,before)


if __name__=='__main__':unittest.main()
