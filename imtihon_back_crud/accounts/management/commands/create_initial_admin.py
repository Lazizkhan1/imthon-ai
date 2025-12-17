"""
Django management command to create an initial admin user if no users exist in the database.
Usage: python manage.py create_initial_admin
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import IntegrityError


class Command(BaseCommand):
    help = 'Creates an initial admin user if no users exist in the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            default='admin',
            help='Username for the admin user (default: admin)'
        )
        parser.add_argument(
            '--email',
            type=str,
            default='admin@example.com',
            help='Email for the admin user (default: admin@example.com)'
        )
        parser.add_argument(
            '--password',
            type=str,
            default='admin123',
            help='Password for the admin user (default: admin123)'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force create admin user even if users exist'
        )

    def handle(self, *args, **options):
        User = get_user_model()
        username = options['username']
        email = options['email']
        password = options['password']
        force = options['force']

        # Check if any users exist
        user_count = User.objects.count()

        if user_count > 0 and not force:
            self.stdout.write(
                self.style.WARNING(
                    f'Users already exist in the database ({user_count} users found). '
                    'Skipping admin user creation.'
                )
            )
            self.stdout.write(
                self.style.NOTICE(
                    'Use --force flag to create admin user anyway.'
                )
            )
            return

        # Check if admin user with this username already exists
        if User.objects.filter(username=username).exists():
            self.stdout.write(
                self.style.WARNING(
                    f'User with username "{username}" already exists. Skipping creation.'
                )
            )
            return

        try:
            # Create superuser
            user = User.objects.create_superuser(
                username=username,
                email=email,
                password=password
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f'✓ Successfully created admin user!'
                )
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f'  Username: {username}'
                )
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f'  Email: {email}'
                )
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f'  Password: {password}'
                )
            )
            self.stdout.write(
                self.style.WARNING(
                    '\n⚠ IMPORTANT: Change the default password after first login!'
                )
            )

        except IntegrityError as e:
            self.stdout.write(
                self.style.ERROR(
                    f'✗ Error creating admin user: {str(e)}'
                )
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(
                    f'✗ Unexpected error: {str(e)}'
                )
            )

