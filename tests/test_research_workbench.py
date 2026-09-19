import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from app.api.v1 import research
from app.api.v1.raw_data import get_finance_card_api
from app.models.models import StockBasic, IndexMember, Income, BalanceSheet, CashFlow, FinaIndicator, DailyBasic, FinaMainbz
from app.service import sync_jobs

class ResearchSearchTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite:///:memory:')
        StockBasic.__table__.create(self.engine)
        self.db = Session(self.engine)
        self.db.add_all([
            StockBasic(ts_code='600519.SH', symbol='600519', name='贵州茅台', cnspell='gzmt', list_status='L'),
            StockBasic(ts_code='600518.SH', symbol='600518', name='茅台测试', cnspell='mtest', list_status='L'),
            StockBasic(ts_code='600517.SH', symbol='600517', name='退市茅台', list_status='D'),
        ])
        self.db.commit()
    def tearDown(self):
        self.db.close(); self.engine.dispose()
    def test_name_code_and_spelling(self):
        self.assertEqual(len(research.search_stocks('茅台', 12, self.db)['data']), 2)
        self.assertEqual(research.search_stocks('600519', 12, self.db)['data'][0]['name'], '贵州茅台')
        self.assertEqual(research.search_stocks('GZMT', 12, self.db)['data'][0]['tsCode'], '600519.SH')
    def test_literal_wildcard_and_empty(self):
        self.assertEqual(research.search_stocks('%', 12, self.db)['data'], [])
        self.assertEqual(research.search_stocks('  ', 12, self.db)['data'], [])

class ReportTest(unittest.TestCase):
    def test_report_lookup_and_traversal(self):
        from fastapi import HTTPException
        with tempfile.TemporaryDirectory() as tmp, patch.object(research, 'REPORT_ROOT', Path(tmp)):
            directory = Path(tmp) / '600519_贵州茅台'; directory.mkdir()
            (directory / 'value_600519_贵州茅台_2609180100.md').write_text('测试报告', encoding='utf-8')
            (directory / 'analysis_600519_贵州茅台_2609180200.html').write_text('<h1>HTML 报告</h1>', encoding='utf-8')
            (directory / 'ignored.txt').write_text('不应出现', encoding='utf-8')
            entries = research.list_reports('600519.SH')['data']
            self.assertEqual(len(entries), 2)
            html_report = research.read_report('600519.SH', entries[0]['name'])['data']
            self.assertEqual(html_report['format'], 'html')
            self.assertEqual(html_report['content'], '<h1>HTML 报告</h1>')
            markdown_report = research.read_report('600519.SH', entries[1]['name'])['data']
            self.assertEqual(markdown_report['format'], 'markdown')
            with self.assertRaises(HTTPException): research.list_reports('../')
            with self.assertRaises(HTTPException): research.read_report('600519.SH', '../../secret.md')

class FinancialValuationTest(unittest.TestCase):
    def test_announcement_valuation_without_period_query_growth(self):
        engine = create_engine('sqlite:///:memory:')
        for model in [StockBasic, IndexMember, Income, BalanceSheet, CashFlow, FinaIndicator, DailyBasic, FinaMainbz]: model.__table__.create(engine)
        with Session(engine) as db:
            db.add(StockBasic(ts_code='600519.SH', name='贵州茅台'))
            for year in range(2020, 2025):
                db.add(Income(ts_code='600519.SH', ann_date=f'{year+1}0401', end_date=f'{year}1231', report_type='1', revenue=100, n_income_attr_p=20))
                db.add(DailyBasic(ts_code='600519.SH', trade_date=f'{year+1}0331', close=year, pe_ttm=10))
                db.add(DailyBasic(ts_code='600519.SH', trade_date=f'{year+1}0402', close=999, pe_ttm=20))
            db.commit()
            queries = []
            def record(conn, cursor, statement, parameters, context, executemany):
                if 'daily_basic' in statement.lower(): queries.append(statement)
            event.listen(engine, 'before_cursor_execute', record)
            result = get_finance_card_api('600519.SH', 10, db)['data']
            self.assertEqual([p['close'] for p in result['financeSeries']], list(range(2020, 2025)))
            self.assertTrue(all(p['valuationDate'].endswith('-03-31') for p in result['financeSeries']))
            self.assertLessEqual(len(queries), 3)
        engine.dispose()

class SyncJobTest(unittest.TestCase):
    def test_allowlist_lock_and_failed_runner(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(sync_jobs, 'JOB_DIR', Path(tmp)), patch.object(sync_jobs, 'LOCK', Path(tmp)/'active.lock'):
            with self.assertRaises(ValueError): sync_jobs.start_job('shell')
            with patch.object(sync_jobs.subprocess, 'Popen', return_value=SimpleNamespace(pid=os.getpid())) as spawn, patch.object(sync_jobs.threading.Thread, 'start'):
                state = sync_jobs.start_job('daily')
                self.assertNotIn('shell', spawn.call_args.kwargs)
                with self.assertRaises(RuntimeError): sync_jobs.start_job('full')
            with patch.object(sync_jobs.subprocess, 'run', return_value=SimpleNamespace(returncode=1)) as run:
                with patch.dict(os.environ, {'TUSHARE_TOKEN': 'stale-process-token'}):
                    sync_jobs.run_job(state['id'])
                self.assertEqual(run.call_args.args[0][-1], '--daily')
                self.assertNotIn('TUSHARE_TOKEN', run.call_args.kwargs['env'])
            result = sync_jobs.get_jobs()[0]
            self.assertEqual(result['status'], 'failed')
            self.assertEqual(result['exitCode'], 1)
            self.assertFalse(sync_jobs.LOCK.exists())
    def test_start_failure_releases_lock(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(sync_jobs, 'JOB_DIR', Path(tmp)), patch.object(sync_jobs, 'LOCK', Path(tmp)/'active.lock'), patch.object(sync_jobs.subprocess, 'Popen', side_effect=OSError('test')):
            with self.assertRaises(OSError): sync_jobs.start_job('daily')
            self.assertFalse(sync_jobs.LOCK.exists())
            self.assertEqual(sync_jobs.get_jobs()[0]['status'], 'failed')


class SyncAccessTest(unittest.TestCase):
    def test_local_environment_and_origin_boundary(self):
        from starlette.requests import Request
        from fastapi import HTTPException
        from app.api.v1.sync_jobs import local_access
        from app.config import settings
        def req(client='127.0.0.1', origin='http://localhost:5100', method='POST'):
            return Request({'type':'http','method':method,'path':'/api/sync/jobs','headers':[(b'origin',origin.encode())] if origin else [],'client':(client,1234)})
        with patch.object(settings, 'ENVIRONMENT', 'development'):
            local_access(req())
            for request in [req(client='192.168.1.10'),req(origin='https://attacker.example'),req(origin=None)]:
                with self.assertRaises(HTTPException): local_access(request)
        with patch.object(settings, 'ENVIRONMENT', 'production'):
            with self.assertRaises(HTTPException): local_access(req())

if __name__ == '__main__': unittest.main()
