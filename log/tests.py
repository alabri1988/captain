import io
import os
import subprocess
import sys
from itertools import groupby
from datetime import date
from pathlib import Path

from openpyxl import load_workbook
from django.test import TestCase

from . import calc
from .models import Day


def _filtered(year=None, month=None):
    data = [calc.row(d) for d in Day.objects.order_by("date")]
    if year:
        data = [r for r in data if r["date"].year == int(year)]
    if month:
        data = [r for r in data if r["date"].month == int(month)]
    return data


def _periods(data):
    return [(key, calc.total(list(group))) for key, group in groupby(data, key=lambda r: calc.period(r["date"]))]


class SecretKeyEnvironmentTests(TestCase):
    def test_secret_key_comes_from_environment(self):
        env = dict(os.environ, SECRET_KEY="test-secret-key-123")
        code = (
            "import os; "
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings'); "
            "import django; django.setup(); "
            "from django.conf import settings; print(settings.SECRET_KEY)"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=Path(__file__).resolve().parents[1],
            env=env, capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), "test-secret-key-123")


class DashboardExcelExportTests(TestCase):
    def setUp(self):
        Day.objects.create(date=date(2026, 11, 25), hours=6, orders=10)
        Day.objects.create(date=date(2026, 11, 28), hours=8, orders=20)
        Day.objects.create(date=date(2026, 12, 5), hours=5, orders=7)
        Day.objects.create(date=date(2027, 1, 5), hours=4, orders=6)

    def test_filtered_summary_uses_filtered_totals(self):
        resp = self.client.get("/dashboard/excel/?year=2026&month=11")
        self.assertEqual(resp.status_code, 200)
        wb = load_workbook(io.BytesIO(resp.content))
        ws = wb["الملخص"]

        expected = calc.total(_filtered(2026, 11))
        row = [c.value for c in ws[2]]
        self.assertEqual(row[0], 2)
        self.assertEqual(row[1], expected["hours"])
        self.assertEqual(row[2], expected["orders"])
        self.assertEqual(row[3], expected["income"])
        self.assertEqual(row[4], expected["fuel"])
        self.assertEqual(row[5], expected["net"])

    def test_periods_use_per_period_totals_not_full_range(self):
        resp = self.client.get("/dashboard/excel/?year=2026&month=11")
        self.assertEqual(resp.status_code, 200)
        ws = load_workbook(io.BytesIO(resp.content))["الفترات"]

        expected = _periods(_filtered(2026, 11))
        self.assertEqual(len(expected), 1)
        for i, (key, totals) in enumerate(expected, start=2):
            row = [c.value for c in ws[i]]
            self.assertEqual(row[1], totals["income"])
            self.assertEqual(row[2], totals["net"])
            self.assertEqual(row[3], totals["fuel"])
            self.assertEqual(row[4], totals["orders"])
            self.assertEqual(row[5], totals["hours"])

    def test_unfiltered_export_includes_every_period(self):
        resp = self.client.get("/dashboard/excel/")
        self.assertEqual(resp.status_code, 200)
        ws = load_workbook(io.BytesIO(resp.content))["الفترات"]

        expected = _periods(_filtered())
        self.assertEqual(len(expected), 3)
        for i, (key, totals) in enumerate(expected, start=2):
            row = [c.value for c in ws[i]]
            self.assertEqual(row[1], totals["income"])
            self.assertEqual(row[2], totals["net"])
            self.assertEqual(row[3], totals["fuel"])
            self.assertEqual(row[4], totals["orders"])
            self.assertEqual(row[5], totals["hours"])