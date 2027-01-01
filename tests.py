import os
import re

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import sys

import django

django.setup()

from datetime import date

from django.db import IntegrityError
from django.test import Client, TestCase, override_settings

from log import calc
from log.models import Day, Expense, Setting
from log.views import DayForm, ExpenseForm


class SettingModelTests(TestCase):
    def test_create_and_read(self):
        Setting.objects.create(key="price", value="2.5")
        self.assertEqual(Setting.objects.get(key="price").value, "2.5")

    def test_key_is_unique(self):
        Setting.objects.create(key="price", value="1")
        with self.assertRaises(IntegrityError):
            Setting.objects.create(key="price", value="2")

    def test_get_setting_uses_database_value(self):
        Setting.objects.create(key="price", value="2.5")
        self.assertEqual(calc.get_setting("price"), 2.5)

    def test_get_setting_defaults_when_missing(self):
        self.assertEqual(calc.get_setting("price"), calc.DEFAULTS["price"])

    def test_get_setting_defaults_on_invalid_value(self):
        Setting.objects.create(key="price", value="not-a-number")
        self.assertEqual(calc.get_setting("price"), calc.DEFAULTS["price"])


class SettingsViewTests(TestCase):
    def test_get_prefills_from_database(self):
        Setting.objects.create(key="price", value="2.5")
        response = self.client.get("/settings/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"].initial["price"], 2.5)

    def test_post_saves_settings(self):
        response = self.client.post("/settings/", {
            "price": "2.5", "kmh": "30", "l100": "9", "fuel": "0.3",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/settings/")
        self.assertEqual(float(Setting.objects.get(key="price").value), 2.5)
        self.assertEqual(float(Setting.objects.get(key="kmh").value), 30)
        self.assertEqual(float(Setting.objects.get(key="l100").value), 9)
        self.assertEqual(float(Setting.objects.get(key="fuel").value), 0.3)

    def test_post_updates_existing_setting(self):
        Setting.objects.create(key="price", value="1.3")
        response = self.client.post("/settings/", {
            "price": "2.5", "kmh": "30", "l100": "9", "fuel": "0.3",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(float(Setting.objects.get(key="price").value), 2.5)
        self.assertEqual(Setting.objects.filter(key="price").count(), 1)

    def test_post_allows_optional_goal(self):
        response = self.client.post("/settings/", {
            "price": "1.3", "kmh": "25", "l100": "8.5", "fuel": "0.229",
            "monthly_goal": "100",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(float(Setting.objects.get(key="monthly_goal").value), 100)

    def test_post_invalid_does_not_save(self):
        response = self.client.post("/settings/", {
            "price": "-1", "kmh": "30", "l100": "9", "fuel": "0.3",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("price", response.context["form"].errors)
        self.assertEqual(Setting.objects.count(), 0)

    def test_post_without_new_year_fields_keeps_existing(self):
        Setting.objects.create(key="new_year", value="2026")
        Setting.objects.create(key="new_year_price", value="2")
        response = self.client.post("/settings/", {
            "price": "1.5", "kmh": "30", "l100": "9", "fuel": "0.3",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(float(Setting.objects.get(key="price").value), 1.5)
        self.assertEqual(int(Setting.objects.get(key="new_year").value), 2026)
        self.assertEqual(float(Setting.objects.get(key="new_year_price").value), 2.0)


class PriceFromSettingsTests(TestCase):
    def test_default_prices(self):
        self.assertEqual(calc.price_for(date(2026, 12, 31)), 1.3)
        self.assertEqual(calc.price_for(date(2027, 1, 1)), 1.1)

    def test_new_year_setting_moves_cutover(self):
        Setting.objects.create(key="new_year", value="2026")
        self.assertEqual(calc.price_for(date(2025, 12, 31)), 1.3)
        self.assertEqual(calc.price_for(date(2026, 1, 1)), 1.1)

    def test_new_year_price_setting(self):
        Setting.objects.create(key="new_year_price", value="2")
        self.assertEqual(calc.price_for(date(2026, 12, 31)), 1.3)
        self.assertEqual(calc.price_for(date(2027, 1, 1)), 2.0)

    def test_new_year_accepts_iso_date(self):
        Setting.objects.create(key="new_year", value="2026-06-01")
        self.assertEqual(calc.price_for(date(2026, 5, 31)), 1.3)
        self.assertEqual(calc.price_for(date(2026, 6, 1)), 1.1)

    def test_new_year_date_setting(self):
        Setting.objects.create(key="new_year_date", value="2026-07-01")
        self.assertEqual(calc.price_for(date(2026, 6, 30)), 1.3)
        self.assertEqual(calc.price_for(date(2026, 7, 1)), 1.1)

    def test_settings_form_saves_new_year_settings(self):
        response = self.client.post("/settings/", {
            "price": "1.3", "kmh": "25", "l100": "8.5", "fuel": "0.229",
            "new_year": "2026", "new_year_price": "2",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(Setting.objects.get(key="new_year").value), 2026)
        self.assertEqual(float(Setting.objects.get(key="new_year_price").value), 2.0)
        self.assertEqual(calc.price_for(date(2026, 1, 1)), 2.0)

    def test_settings_prefills_new_year_settings(self):
        Setting.objects.create(key="new_year", value="2026")
        Setting.objects.create(key="new_year_price", value="2")
        response = self.client.get("/settings/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"].initial["new_year"], 2026)
        self.assertEqual(response.context["form"].initial["new_year_price"], 2.0)

    def test_settings_form_accepts_iso_new_year(self):
        response = self.client.post("/settings/", {
            "price": "1.3", "kmh": "25", "l100": "8.5", "fuel": "0.229",
            "new_year": "2026-06-01", "new_year_price": "2",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(int(Setting.objects.get(key="new_year").value), 2026)
        self.assertEqual(calc.price_for(date(2026, 6, 1)), 2.0)


class ProductionCsrfTests(TestCase):
    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"], CSRF_TRUSTED_ORIGINS=["https://trusted.example.com"])
    def test_trusted_origin_allows_post(self):
        client = Client(enforce_csrf_checks=True)
        response = client.get("/settings/")
        self.assertEqual(response.status_code, 200)
        match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', response.content.decode())
        self.assertIsNotNone(match)
        response = client.post(
            "/settings/",
            data={
                "csrfmiddlewaretoken": match.group(1),
                "price": "1.3", "kmh": "25", "l100": "8.5", "fuel": "0.229",
                "new_year": "2027", "new_year_price": "1.1",
            },
            HTTP_ORIGIN="https://trusted.example.com",
        )
        self.assertEqual(response.status_code, 302)


class FormValidationTests(TestCase):
    def test_expense_negative_amount_invalid(self):
        form = ExpenseForm(data={"date": "2026-12-01", "category": "وقود", "amount": "-1"})
        self.assertFalse(form.is_valid())
        self.assertIn("amount", form.errors)

    def test_expense_zero_amount_valid(self):
        form = ExpenseForm(data={"date": "2026-12-01", "category": "وقود", "amount": "0"})
        self.assertTrue(form.is_valid(), form.errors)

    def test_expense_nan_amount_invalid(self):
        form = ExpenseForm(data={"date": "2026-12-01", "category": "وقود", "amount": "nan"})
        self.assertFalse(form.is_valid())
        self.assertIn("amount", form.errors)

    def test_day_bounds_and_negative_values(self):
        base = {"date": "2026-12-01"}
        self.assertTrue(DayForm(data={**base, "hours": "0", "orders": "0"}).is_valid())
        self.assertTrue(DayForm(data={**base, "hours": "24", "orders": "0"}).is_valid())
        self.assertFalse(DayForm(data={**base, "hours": "-1", "orders": "1"}).is_valid())
        self.assertFalse(DayForm(data={**base, "hours": "25", "orders": "1"}).is_valid())
        self.assertFalse(DayForm(data={**base, "hours": "8", "orders": "-1"}).is_valid())
        self.assertFalse(DayForm(data={**base, "hours": "nan", "orders": "1"}).is_valid())

    def test_expense_view_rejects_negative_amount(self):
        response = self.client.post("/expenses/", {
            "date": "2026-12-01", "category": "وقود", "amount": "-1",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Expense.objects.count(), 0)

    def test_day_view_rejects_negative_orders(self):
        response = self.client.post("/", {
            "date": "2026-12-01", "hours": "8", "orders": "-1", "details": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Day.objects.filter(date="2026-12-01").exists())


if __name__ == "__main__":
    from django.test.runner import DiscoverRunner

    sys.exit(DiscoverRunner(verbosity=2).run_tests(["tests"]))