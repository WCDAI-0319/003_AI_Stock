import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))


class SavedCalendarTests(unittest.TestCase):
    def setUp(self):
        import rights_saved_calendar_20261027
        self.parse = rights_saved_calendar_20261027.parse_saved_calendar
        self.table = dict(stat='OK', title='115年01月01日 至 115年10月12日 除權除息計算結果表',
                          fields=['資料日期', '股票代號', '股票名稱', '除權息前收盤價',
                                  '除權息參考價', '權值+息值', '權/息', '漲停價格',
                                  '跌停價格', '開盤競價基準', '減除股利參考價', '詳細資料'],
                          strDate='20260101', endDate='20261012',
                          data=[['115年03月20日', '6235', '華孚', '88', '85', '3', '息',
                                 '99', '77', '85', '85', '6235,20260320']])

    def run_parse(self, table=None, **changes):
        body=json.dumps(table or self.table, ensure_ascii=False).encode()
        receipt=dict(kind='TWT49U', status='FETCHED', http_status=200, source_stat='OK',
                     url='https://www.twse.com.tw/rwd/zh/exRight/TWT49U?response=json&startDate=20260101&endDate=20261012',
                     sha256=hashlib.sha256(body).hexdigest())
        receipt.update(changes)
        return self.parse(body, receipt, {('6235', '2026-03-20')})

    def test_source_date_and_literal_detail_agree_and_only_date_is_admitted(self):
        row=self.run_parse()[0]
        self.assertEqual(row['fields'], {'real_ex_date': '2026-03-20'})
        self.assertEqual(row['source_row_index'], 0)
        self.assertEqual(row['source_date_literal'], '115年03月20日')
        self.assertEqual(row['source_event_kind'], '息')

    def test_no_year_or_nearest_join(self):
        table=copy.deepcopy(self.table);table['data'][0][0]='115年03月19日';table['data'][0][11]='6235,20260319'
        self.assertEqual(self.run_parse(table), [])

    def test_detail_parameter_cannot_substitute_for_actual_date(self):
        table=copy.deepcopy(self.table);table['data'][0][0]='115年03月19日'
        with self.assertRaisesRegex(ValueError, 'date/detail'): self.run_parse(table)

    def test_wrong_code_detail_cannot_bind_event(self):
        table=copy.deepcopy(self.table);table['data'][0][11]='9999,20260320'
        with self.assertRaisesRegex(ValueError, 'code/detail'): self.run_parse(table)

    def test_title_schema_and_invalid_date_fail_closed(self):
        for field,value in [('title','其他資料'), ('fields',['股票代號','資料日期'])]:
            table=copy.deepcopy(self.table);table[field]=value
            with self.subTest(field=field), self.assertRaises(ValueError): self.run_parse(table)
        table=copy.deepcopy(self.table);table['data'][0][0]='115年02月30日'
        with self.assertRaises(ValueError): self.run_parse(table)

    def test_hash_endpoint_and_fetch_status_are_bound(self):
        for change in [dict(sha256='0'*64), dict(status='DENIED'), dict(http_status=403),
                       dict(url='https://example.org/rwd/zh/exRight/TWT49U?startDate=20260101&endDate=20261012'),
                       dict(url='https://www.twse.com.tw/rwd/zh/exRight/TWT49U?startDate=20250101&endDate=20261012')]:
            with self.subTest(change=change), self.assertRaises(ValueError): self.run_parse(**change)

    def test_source_date_must_be_within_source_range(self):
        table=copy.deepcopy(self.table);table['data'][0][0]='116年03月20日';table['data'][0][11]='6235,20270320'
        with self.assertRaisesRegex(ValueError,'range'): self.run_parse(table)

    def test_query_and_body_cannot_agree_on_nonexistent_range_boundary(self):
        table=copy.deepcopy(self.table);table['strDate']='20260100'
        with self.assertRaises(ValueError):
            self.run_parse(table,url='https://www.twse.com.tw/rwd/zh/exRight/TWT49U?startDate=20260100&endDate=20261012')

    def test_duplicate_source_rows_remain_separate_evidence(self):
        table=copy.deepcopy(self.table);table['data'].append(copy.deepcopy(table['data'][0]))
        rows=self.run_parse(table)
        self.assertEqual([r['source_row_index'] for r in rows], [0,1])


if __name__=='__main__': unittest.main()
