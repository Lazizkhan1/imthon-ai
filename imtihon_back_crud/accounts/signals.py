"""
Signal handlers for the accounts app.
Automatically creates an initial admin user if no users exist in the database.
"""
from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.contrib.auth import get_user_model
import os


@receiver(post_migrate)
def create_initial_admin(sender, **kwargs):
    """
    Create an initial admin user after migrations if no users exist.
    This runs automatically after 'python manage.py migrate'.

    Default credentials can be set via environment variables:
    - INITIAL_ADMIN_USERNAME (default: admin)
    - INITIAL_ADMIN_EMAIL (default: admin@example.com)
    - INITIAL_ADMIN_PASSWORD (default: admin123)
    """
    # Only run for the accounts app to avoid multiple executions
    if sender.name == 'accounts':
        User = get_user_model()

        # Check if any users exist
        if User.objects.count() == 0:
            username = os.environ.get('INITIAL_ADMIN_USERNAME', 'admin')
            email = os.environ.get('INITIAL_ADMIN_EMAIL', 'admin@example.com')
            password = os.environ.get('INITIAL_ADMIN_PASSWORD', 'admin123')

            try:
                User.objects.create_superuser(
                    username=username,
                    email=email,
                    password=password
                )
                print(f"\n{'='*60}")
                print(f"✓ Initial admin user created successfully!")
                print(f"  Username: {username}")
                print(f"  Email: {email}")
                print(f"  Password: {password}")
                print(f"⚠ IMPORTANT: Change the default password after first login!")
                print(f"{'='*60}\n")
            except Exception as e:
                print(f"\n✗ Error creating initial admin user: {str(e)}\n")

