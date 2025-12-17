#!/usr/bin/env python
"""
Standalone script to check and create initial admin user.
Run this script after setting up your Django environment:
    python check_and_create_admin.py
"""
import os
import sys
import django

# Add the project directory to the Python path
project_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_dir)

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth import get_user_model


def check_and_create_admin():
    """Check if admin user exists, create if not."""
    User = get_user_model()

    print("=" * 60)
    print("Checking database for existing users...")
    print("=" * 60)

    # Check user count
    user_count = User.objects.count()
    print(f"\n📊 Total users in database: {user_count}")

    if user_count > 0:
        print("\n✓ Users exist in the database:")
        for user in User.objects.all()[:10]:  # Show first 10 users
            status = "🔑 Superuser" if user.is_superuser else "👤 Regular user"
            print(f"  - {user.username} ({user.email}) - {status}")

        if user_count > 10:
            print(f"  ... and {user_count - 10} more users")

        print("\n" + "=" * 60)
        print("ℹ️  No action needed - database already has users")
        print("=" * 60)
        return

    # No users exist, create admin
    print("\n⚠️  No users found in database!")
    print("Creating initial admin user...\n")

    # Get credentials from environment or use defaults
    username = os.environ.get('INITIAL_ADMIN_USERNAME', 'admin')
    email = os.environ.get('INITIAL_ADMIN_EMAIL', 'admin@example.com')
    password = os.environ.get('INITIAL_ADMIN_PASSWORD', 'admin123')

    try:
        user = User.objects.create_superuser(
            username=username,
            email=email,
            password=password
        )

        print("=" * 60)
        print("✅ SUCCESS! Admin user created successfully!")
        print("=" * 60)
        print(f"\n📋 Credentials:")
        print(f"   Username: {username}")
        print(f"   Email:    {email}")
        print(f"   Password: {password}")
        print(f"\n🔗 Login URL: http://127.0.0.1:8000/admin/")
        print(f"\n⚠️  IMPORTANT: Change the default password after first login!")
        print("=" * 60)

    except Exception as e:
        print("=" * 60)
        print(f"❌ ERROR: Failed to create admin user")
        print("=" * 60)
        print(f"\nError details: {str(e)}")
        print("\nPlease check:")
        print("  1. Database connection is working")
        print("  2. Migrations have been applied (python manage.py migrate)")
        print("  3. Django settings are correct")
        sys.exit(1)


if __name__ == '__main__':
    try:
        check_and_create_admin()
    except Exception as e:
        print(f"\n❌ Fatal error: {str(e)}")
        print("\nMake sure you:")
        print("  1. Have Django installed (pip install -r requirements.txt)")
        print("  2. Are in the correct directory (imtihon_back_crud)")
        print("  3. Have database configured and running")
        sys.exit(1)

