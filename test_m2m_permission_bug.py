"""
Test case to reproduce the bug where admin inlines for auto-created
ManyToManyFields are editable even when user only has view permission.
"""
from django.contrib.admin import ModelAdmin, TabularInline, site
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.test import TestCase, RequestFactory, override_settings
from django.urls import path

# Create test models
class Photo(models.Model):
    name = models.CharField(max_length=100, default='photo')

    class Meta:
        app_label = 'test_app'

class Report(models.Model):
    name = models.CharField(max_length=100, default='report')
    photos = models.ManyToManyField(Photo)

    class Meta:
        app_label = 'test_app'

# Create admin inline
class ReportPhotoInlineModelAdmin(TabularInline):
    model = Report.photos.through
    show_change_link = True

class ReportAdmin(ModelAdmin):
    inlines = [ReportPhotoInlineModelAdmin]

# Register admin
site.register(Report, ReportAdmin)

# Test URLs
urlpatterns = [
    path('admin/', site.urls),
]

@override_settings(ROOT_URLCONF=__name__)
class ManyToManyInlinePermissionTest(TestCase):
    """Test that M2M inlines respect view-only permissions."""

    @classmethod
    def setUpTestData(cls):
        # Create a user with only view permission
        cls.view_only_user = User.objects.create_user(
            username='viewonly',
            password='secret'
        )

        # Get content types
        report_ct = ContentType.objects.get_for_model(Report)
        photo_ct = ContentType.objects.get_for_model(Photo)

        # Give the user view permission for Report
        view_report_perm = Permission.objects.get(
            content_type=report_ct,
            codename='view_report'
        )
        cls.view_only_user.user_permissions.add(view_report_perm)

        # Give the user view permission for Photo
        view_photo_perm = Permission.objects.get(
            content_type=photo_ct,
            codename='view_photo'
        )
        cls.view_only_user.user_permissions.add(view_photo_perm)

        # Create test data
        cls.report = Report.objects.create(name='Test Report')
        cls.photo1 = Photo.objects.create(name='Photo 1')
        cls.photo2 = Photo.objects.create(name='Photo 2')
        cls.report.photos.add(cls.photo1)

    def test_m2m_inline_not_editable_with_view_permission(self):
        """
        Test that a user with only view permission cannot edit M2M inline.
        """
        factory = RequestFactory()
        request = factory.get('/')
        request.user = self.view_only_user

        # Get the inline instance
        report_admin = site._registry[Report]
        inline_instances = report_admin.get_inline_instances(request, self.report)

        self.assertEqual(len(inline_instances), 1)
        inline = inline_instances[0]

        # Check permissions
        print(f"has_view_permission: {inline.has_view_permission(request, self.report)}")
        print(f"has_add_permission: {inline.has_add_permission(request, self.report)}")
        print(f"has_change_permission: {inline.has_change_permission(request, self.report)}")
        print(f"has_delete_permission: {inline.has_delete_permission(request, self.report)}")
        print(f"opts.auto_created: {inline.opts.auto_created}")

        # User should have view permission
        self.assertTrue(inline.has_view_permission(request, self.report))

        # User should NOT have add, change, or delete permissions
        # This is the bug - currently these return True when they should return False
        self.assertFalse(
            inline.has_add_permission(request, self.report),
            "User with only view permission should not have add permission"
        )
        self.assertFalse(
            inline.has_change_permission(request, self.report),
            "User with only view permission should not have change permission"
        )
        self.assertFalse(
            inline.has_delete_permission(request, self.report),
            "User with only view permission should not have delete permission"
        )

if __name__ == '__main__':
    import django
    from django.conf import settings

    if not settings.configured:
        settings.configure(
            DEBUG=True,
            DATABASES={
                'default': {
                    'ENGINE': 'django.db.backends.sqlite3',
                    'NAME': ':memory:',
                }
            },
            INSTALLED_APPS=[
                'django.contrib.contenttypes',
                'django.contrib.auth',
                'django.contrib.admin',
            ],
            SECRET_KEY='test-secret-key',
        )
        django.setup()

    # Create tables
    from django.core.management import call_command
    call_command('migrate', '--run-syncdb', verbosity=0)

    # Run the test
    import unittest
    suite = unittest.TestLoader().loadTestsFromTestCase(ManyToManyInlinePermissionTest)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    # Print result
    if result.wasSuccessful():
        print("\n✓ All tests passed!")
    else:
        print("\n✗ Tests failed!")
        for failure in result.failures:
            print(f"\nFailure: {failure[0]}")
            print(failure[1])
