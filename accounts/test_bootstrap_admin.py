import os
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase


class DeploymentAdminTests(TestCase):
    def sync(self, password, **options):
        with patch.dict(os.environ, {
            'DJANGO_SUPERUSER_USERNAME': 'operator',
            'DJANGO_SUPERUSER_PASSWORD': password,
        }):
            call_command('bootstrap_admin', verbosity=0, **options)

    def test_changed_secret_rotates_password_once(self):
        other = User.objects.create_superuser('other', password='old-password')
        self.sync('First-Deployment-Secret-348!')
        account = User.objects.get(username='operator')
        self.sync('Second-Deployment-Secret-951!')
        account.refresh_from_db()
        self.assertTrue(account.check_password('Second-Deployment-Secret-951!'))
        self.assertFalse(account.check_password('First-Deployment-Secret-348!'))
        synced_hash = account.password
        self.sync('Second-Deployment-Secret-951!')
        account.refresh_from_db()
        self.assertEqual(account.password, synced_hash)
        other.refresh_from_db()
        self.assertTrue(other.check_password('old-password'))

    def test_weak_replacement_preserves_current_password(self):
        account = User.objects.create_superuser('operator', password='Original-Secret-735!')
        with self.assertRaises(CommandError):
            self.sync('123')
        account.refresh_from_db()
        self.assertTrue(account.check_password('Original-Secret-735!'))

    def test_non_admin_collision_preserves_account(self):
        account = User.objects.create_user('operator', password='original')
        with self.assertRaises(CommandError):
            self.sync('Second-Deployment-Secret-951!')
        account.refresh_from_db()
        self.assertFalse(account.is_superuser)
        self.assertTrue(account.check_password('original'))

    def test_invalid_setting_logs_warning_and_allows_startup(self):
        account = User.objects.create_superuser('operator', password='Original-Secret-735!')
        messages = StringIO()
        self.sync('123', warn_on_invalid=True, stderr=messages)
        self.assertIn('Administrator configuration skipped', messages.getvalue())
        account.refresh_from_db()
        self.assertTrue(account.check_password('Original-Secret-735!'))
