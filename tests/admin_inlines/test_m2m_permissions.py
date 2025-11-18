"""
Tests for ManyToMany inline permissions (regression test for the bug where
inlines for auto-created ManyToManyFields are editable with only view permission).
"""
from django.contrib.admin import TabularInline, site
from django.contrib.auth.models import Permission, User
from django.test import RequestFactory, TestCase, override_settings

from .models import Author, Book


class BookInline(TabularInline):
    model = Author.books.through
    extra = 1


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class TestManyToManyInlinePermissions(TestCase):
    """
    Test that ManyToMany inline permissions work correctly.
    Users with only view permission should not be able to add/change/delete
    items in the ManyToMany relationship.
    """
    factory = RequestFactory()

    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            username='super', email='super@example.com', password='secret'
        )
        # Create a user with only view permission on Book
        cls.view_user = User.objects.create_user(
            username='viewer', email='viewer@example.com', password='secret'
        )
        # Grant view permission on Book
        book_view_perm = Permission.objects.get(
            content_type__app_label='admin_inlines',
            codename='view_book'
        )
        cls.view_user.user_permissions.add(book_view_perm)

        # Grant view and change permissions on Author to allow access to the change form
        author_view_perm = Permission.objects.get(
            content_type__app_label='admin_inlines',
            codename='view_author'
        )
        author_change_perm = Permission.objects.get(
            content_type__app_label='admin_inlines',
            codename='change_author'
        )
        cls.view_user.user_permissions.add(author_view_perm, author_change_perm)

        cls.author = Author.objects.create(name='Test Author')

    def test_view_only_permission_should_not_allow_add(self):
        """
        User with only view permission on the target model should not have
        add permission on the auto-created through model.
        """
        request = self.factory.get('/')
        request.user = self.view_user

        inline = BookInline(Author, site)
        self.assertFalse(
            inline.has_add_permission(request, self.author),
            "User with only view permission should not have add permission on M2M inline"
        )

    def test_view_only_permission_should_not_allow_change(self):
        """
        User with only view permission on the target model should not have
        change permission on the auto-created through model.
        """
        request = self.factory.get('/')
        request.user = self.view_user

        inline = BookInline(Author, site)
        self.assertFalse(
            inline.has_change_permission(request, self.author),
            "User with only view permission should not have change permission on M2M inline"
        )

    def test_view_only_permission_should_not_allow_delete(self):
        """
        User with only view permission on the target model should not have
        delete permission on the auto-created through model.
        """
        request = self.factory.get('/')
        request.user = self.view_user

        inline = BookInline(Author, site)
        self.assertFalse(
            inline.has_delete_permission(request, self.author),
            "User with only view permission should not have delete permission on M2M inline"
        )

    def test_view_only_permission_should_allow_view(self):
        """
        User with only view permission on the target model should have
        view permission on the auto-created through model.
        """
        request = self.factory.get('/')
        request.user = self.view_user

        inline = BookInline(Author, site)
        self.assertTrue(
            inline.has_view_permission(request, self.author),
            "User with view permission should have view permission on M2M inline"
        )

    def test_change_permission_allows_add_change_delete(self):
        """
        User with change permission on the target model should have
        add, change, and delete permissions on the auto-created through model.
        """
        # Create a user with change permission on Book
        change_user = User.objects.create_user(
            username='changer', email='changer@example.com', password='secret'
        )
        book_change_perm = Permission.objects.get(
            content_type__app_label='admin_inlines',
            codename='change_book'
        )
        change_user.user_permissions.add(book_change_perm)

        # Grant permissions on Author
        author_view_perm = Permission.objects.get(
            content_type__app_label='admin_inlines',
            codename='view_author'
        )
        author_change_perm = Permission.objects.get(
            content_type__app_label='admin_inlines',
            codename='change_author'
        )
        change_user.user_permissions.add(author_view_perm, author_change_perm)

        request = self.factory.get('/')
        request.user = change_user

        inline = BookInline(Author, site)
        self.assertTrue(
            inline.has_add_permission(request, self.author),
            "User with change permission should have add permission on M2M inline"
        )
        self.assertTrue(
            inline.has_change_permission(request, self.author),
            "User with change permission should have change permission on M2M inline"
        )
        self.assertTrue(
            inline.has_delete_permission(request, self.author),
            "User with change permission should have delete permission on M2M inline"
        )
