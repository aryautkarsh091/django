"""
Test for auto-created ManyToMany inline permissions bug.
Regression test for the issue where admin inlines for auto-created
ManyToManyFields are editable if the user only has the view permission.
"""
from django.contrib.admin import ModelAdmin, TabularInline, site
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings

from .models import Author, Book


class BookInline(TabularInline):
    model = Author.books.through
    extra = 1


class AuthorAdmin(ModelAdmin):
    inlines = [BookInline]


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class TestManyToManyInlinePermissions(TestCase):
    """Test that ManyToMany inlines respect view-only permissions."""

    @classmethod
    def setUpTestData(cls):
        cls.factory = RequestFactory()
        # Create a user with only view permission on Book
        cls.view_only_user = User.objects.create_user(
            username='viewonly',
            password='secret'
        )
        # Give the user view permission on Book (the related model)
        book_ct = ContentType.objects.get_for_model(Book)
        view_perm = Permission.objects.get(
            content_type=book_ct,
            codename='view_book'
        )
        cls.view_only_user.user_permissions.add(view_perm)

        # Create a user with change permission on Book
        cls.change_user = User.objects.create_user(
            username='changeuser',
            password='secret'
        )
        change_perm = Permission.objects.get(
            content_type=book_ct,
            codename='change_book'
        )
        cls.change_user.user_permissions.add(change_perm)

    def test_view_only_permission_does_not_allow_add(self):
        """User with only view permission should not be able to add inline items."""
        request = self.factory.get('/')
        request.user = self.view_only_user

        inline = BookInline(Author, site)

        # User should NOT have add permission on the auto-created through model
        self.assertFalse(inline.has_add_permission(request, None))

    def test_view_only_permission_does_not_allow_change(self):
        """User with only view permission should not be able to change inline items."""
        request = self.factory.get('/')
        request.user = self.view_only_user

        inline = BookInline(Author, site)

        # User should NOT have change permission on the auto-created through model
        self.assertFalse(inline.has_change_permission(request, None))

    def test_view_only_permission_does_not_allow_delete(self):
        """User with only view permission should not be able to delete inline items."""
        request = self.factory.get('/')
        request.user = self.view_only_user

        inline = BookInline(Author, site)

        # User should NOT have delete permission on the auto-created through model
        self.assertFalse(inline.has_delete_permission(request, None))

    def test_view_only_permission_allows_view(self):
        """User with only view permission should be able to view inline items."""
        request = self.factory.get('/')
        request.user = self.view_only_user

        inline = BookInline(Author, site)

        # User SHOULD have view permission on the auto-created through model
        self.assertTrue(inline.has_view_permission(request, None))

    def test_change_permission_allows_all(self):
        """User with change permission should be able to add, change, and delete inline items."""
        request = self.factory.get('/')
        request.user = self.change_user

        inline = BookInline(Author, site)

        # User SHOULD have all permissions on the auto-created through model
        self.assertTrue(inline.has_add_permission(request, None))
        self.assertTrue(inline.has_change_permission(request, None))
        self.assertTrue(inline.has_delete_permission(request, None))
        self.assertTrue(inline.has_view_permission(request, None))
