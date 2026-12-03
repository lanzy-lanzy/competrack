import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction


class Command(BaseCommand):
    help = 'Create the configured superuser or sync its password with the deployment secret.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--warn-on-invalid', action='store_true',
            help='Keep the service available when administrator settings are invalid.',
        )

    def handle(self, *args, **options):
        try:
            self.sync_admin()
        except CommandError as exc:
            if not options['warn_on_invalid']:
                raise
            self.stderr.write(f'Administrator configuration skipped: {exc}')

    @transaction.atomic
    def sync_admin(self):
        username = os.environ.get('DJANGO_SUPERUSER_USERNAME', '').strip()
        password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', '')
        if not username and not password:
            return
        if not username or not password:
            raise CommandError('Set both DJANGO_SUPERUSER_USERNAME and DJANGO_SUPERUSER_PASSWORD.')

        User = get_user_model()
        email = os.environ.get('DJANGO_SUPERUSER_EMAIL', '').strip()
        existing = User.objects.select_for_update().filter(username=username).first()
        if existing is None:
            try:
                with transaction.atomic():
                    validate_password(password, User(username=username, email=email))
                    User.objects.create_superuser(username=username, email=email, password=password)
                self.stdout.write('Deployment administrator created.')
                return
            except ValidationError as exc:
                raise CommandError(' '.join(exc.messages)) from None
            except IntegrityError:
                existing = User.objects.select_for_update().filter(username=username).first()
                if existing is None:
                    raise
        if not existing.is_superuser:
            raise CommandError('The requested administrator username is already in use.')
        if existing.check_password(password):
            return
        try:
            validate_password(password, existing)
        except ValidationError as exc:
            raise CommandError(' '.join(exc.messages)) from None
        existing.set_password(password)
        existing.save(update_fields=['password'])
        self.stdout.write('Deployment administrator password updated.')
