"""
Tests for admin inline permissions, especially for auto-created ManyToMany models.
"""
from django.contrib.admin import TabularInline
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings

from .admin import site as admin_site
from .models import Author, Book


class ReportPhotoInlineModelAdmin(TabularInline):
    model = Author.books.through
    show_change_link = True


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class TestInlinePermissions(TestCase):
    """
    Test that inlines for auto-created ManyToManyFields respect view-only permissions.
    Regression test for ticket #31395.
    """

    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            username='super', email='super@example.com', password='secret'
        )
        # Create a user with only view permission on Book
        cls.view_only_user = User.objects.create_user(
            username='viewer', email='viewer@example.com', password='secret'
        )
        book_content_type = ContentType.objects.get_for_model(Book)
        view_permission = Permission.objects.get(
            content_type=book_content_type,
            codename='view_book',
        )
        cls.view_only_user.user_permissions.add(view_permission)

        # Also add view permission for Author
        author_content_type = ContentType.objects.get_for_model(Author)
        view_author_permission = Permission.objects.get(
            content_type=author_content_type,
            codename='view_author',
        )
        cls.view_only_user.user_permissions.add(view_author_permission)

    def setUp(self):
        self.factory = RequestFactory()

    def test_auto_created_inline_has_add_permission_view_only(self):
        """
        For auto-created ManyToMany through models, has_add_permission should
        return False if the user only has view permission.
        """
        inline = ReportPhotoInlineModelAdmin(Author, admin_site)
        request = self.factory.get('/')
        request.user = self.view_only_user

        # User with only view permission should not be able to add
        self.assertFalse(inline.has_add_permission(request, None))

    def test_auto_created_inline_has_change_permission_view_only(self):
        """
        For auto-created ManyToMany through models, has_change_permission should
        return False if the user only has view permission.
        """
        inline = ReportPhotoInlineModelAdmin(Author, admin_site)
        request = self.factory.get('/')
        request.user = self.view_only_user

        # User with only view permission should not be able to change
        self.assertFalse(inline.has_change_permission(request, None))

    def test_auto_created_inline_has_delete_permission_view_only(self):
        """
        For auto-created ManyToMany through models, has_delete_permission should
        return False if the user only has view permission.
        """
        inline = ReportPhotoInlineModelAdmin(Author, admin_site)
        request = self.factory.get('/')
        request.user = self.view_only_user

        # User with only view permission should not be able to delete
        self.assertFalse(inline.has_delete_permission(request, None))

    def test_auto_created_inline_has_view_permission_view_only(self):
        """
        For auto-created ManyToMany through models, has_view_permission should
        return True if the user has view permission.
        """
        inline = ReportPhotoInlineModelAdmin(Author, admin_site)
        request = self.factory.get('/')
        request.user = self.view_only_user

        # User with view permission should be able to view
        self.assertTrue(inline.has_view_permission(request, None))

    def test_auto_created_inline_with_change_permission(self):
        """
        For auto-created ManyToMany through models, users with change permission
        should be able to add, change, and delete.
        """
        # Add change permission for Book
        book_content_type = ContentType.objects.get_for_model(Book)
        change_permission = Permission.objects.get(
            content_type=book_content_type,
            codename='change_book',
        )
        self.view_only_user.user_permissions.add(change_permission)
        # Refresh the user to clear the permission cache
        self.view_only_user = User.objects.get(pk=self.view_only_user.pk)

        inline = ReportPhotoInlineModelAdmin(Author, admin_site)
        request = self.factory.get('/')
        request.user = self.view_only_user

        # User with change permission should be able to add, change, and delete
        self.assertTrue(inline.has_add_permission(request, None))
        self.assertTrue(inline.has_change_permission(request, None))
        self.assertTrue(inline.has_delete_permission(request, None))
        self.assertTrue(inline.has_view_permission(request, None))
