import io
import json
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


class DeploymentSettingsTests(TestCase):
    probe = (
        "import os, json; "
        "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings'); "
        "import django; django.setup(); "
        "from django.conf import settings; "
        "print(json.dumps(settings.DEBUG)); "
        "print(json.dumps(settings.ALLOWED_HOSTS)); "
        "print(json.dumps(settings.CSRF_TRUSTED_ORIGINS))"
    )

    def _probe(self, **env_vars):
        env = {k: v for k, v in os.environ.items() if k not in ("DEBUG", "ALLOWED_HOSTS", "CSRF_TRUSTED_ORIGINS")}
        env.update({k: str(v) for k, v in env_vars.items()})
        result = subprocess.run(
            [sys.executable, "-c", self.probe],
            cwd=Path(__file__).resolve().parents[1],
            env=env, capture_output=True, text=True, check=True)
        return [json.loads(line) for line in result.stdout.strip().splitlines()]

    def test_debug_defaults_false(self):
        debug, hosts, origins = self._probe()
        self.assertFalse(debug)
        self.assertEqual(hosts, ["127.0.0.1", "localhost", "testserver"])
        self.assertEqual(origins, [])

    def test_debug_can_be_enabled(self):
        self.assertTrue(self._probe(DEBUG="true")[0])
        self.assertFalse(self._probe(DEBUG="0")[0])

    def test_allowed_hosts_from_env(self):
        _, hosts, _ = self._probe(ALLOWED_HOSTS="example.com, www.example.com")
        self.assertEqual(hosts, ["example.com", "www.example.com"])

    def test_csrf_trusted_origins_from_env(self):
        _, _, origins = self._probe(CSRF_TRUSTED_ORIGINS="https://example.com,https://www.example.com")
        self.assertEqual(origins, ["https://example.com", "https://www.example.com"])


class NavigationTests(TestCase):
    def test_orders_nav_links_to_index(self):
        for url in ("/dashboard/", "/expenses/", "/settings/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'href="/index/">قائمة الطلبات')

    def test_index_nav_and_reset_use_index(self):
        response = self.client.get("/index/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/index/" class="active" aria-current="page">قائمة الطلبات')
        self.assertContains(response, 'href="/index/">إعادة ضبط')

    def test_dashboard_calendar_opens_index(self):
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/index/?date=')

    def test_index_edit_links_use_index(self):
        Day.objects.create(date=date(2026, 12, 5), hours=6, orders=3)
        response = self.client.get("/index/?year=2026&month=12")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/index/?edit=2026-12-05"')


class DashboardPeriodTotalsTests(TestCase):
    def setUp(self):
        Day.objects.create(date=date(2026, 12, 1), hours=4, orders=10)
        Day.objects.create(date=date(2026, 12, 5), hours=4, orders=20)
        Day.objects.create(date=date(2026, 12, 11), hours=4, orders=30)
        Day.objects.create(date=date(2026, 12, 25), hours=4, orders=40)

    def test_period_cards_use_period_totals_not_month_total(self):
        response = self.client.get("/dashboard/?year=2026&month=12")
        self.assertEqual(response.status_code, 200)
        ctx = response.context
        monthly = calc.total(_filtered(2026, 12))
        self.assertEqual(ctx["total"], monthly)

        expected = {
            "1-10 / 12-2026": calc.total([r for r in _filtered(2026, 12) if r["date"].day <= 10]),
            "11-20 / 12-2026": calc.total([r for r in _filtered(2026, 12) if 11 <= r["date"].day <= 20]),
            "21-31 / 12-2026": calc.total([r for r in _filtered(2026, 12) if r["date"].day >= 21]),
        }
        self.assertEqual(len(ctx["periods"]), 3)
        for period in ctx["periods"]:
            totals = expected[period["label"]]
            self.assertEqual(period["income"], totals["income"])
            self.assertEqual(period["net"], totals["net"])
            self.assertEqual(period["fuel"], totals["fuel"])
            self.assertEqual(period["orders"], totals["orders"])
            self.assertEqual(period["net_after_expenses"], round(totals["net"], 2))

        self.assertNotEqual(ctx["periods"][0]["fuel"], monthly["fuel"])
        self.assertNotEqual(ctx["periods"][0]["net"], monthly["net"])

    def test_dashboard_context_total_is_not_none(self):
        response = self.client.get("/dashboard/?year=2026&month=12")
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.context["total"], dict)
        self.assertIn("fuel", response.context["total"])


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