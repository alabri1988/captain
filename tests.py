import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import sys

import django

django.setup()

from django.db import IntegrityError
from django.test import TestCase

from log import calc
from log.models import Setting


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


if __name__ == "__main__":
    from django.test.runner import DiscoverRunner

    sys.exit(DiscoverRunner(verbosity=2).run_tests(["tests"]))