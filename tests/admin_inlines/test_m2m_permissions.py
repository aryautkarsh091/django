"""
Tests for ManyToMany inline permissions with auto-created intermediate models.

Regression tests for the issue where users with only view permission on a
related model could still add/change/delete ManyToMany relationships through
auto-created intermediate models.

This was a security issue that allowed permission escalation.
"""
from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings

from .models import Author, Book


class TestManyToManyInlinePermissions(TestCase):
    """
    Test that auto-created ManyToMany inlines respect view-only permissions.

    Regression test for the issue where users with only view permission on a
    related model could still add/change/delete ManyToMany relationships through
    auto-created intermediate models.
    """

    @classmethod
    def setUpTestData(cls):
        # Create a user with view permission only for Book model
        cls.view_only_user = User.objects.create_user(
            username='viewonly',
            password='secret'
        )

        # Give user view permission for Book
        book_ct = ContentType.objects.get_for_model(Book)
        view_permission = Permission.objects.get(
            content_type=book_ct,
            codename='view_book'
        )
        cls.view_only_user.user_permissions.add(view_permission)

        # Create a user with change permission for Book model
        cls.change_user = User.objects.create_user(
            username='changeuser',
            password='secret'
        )
        change_permission = Permission.objects.get(
            content_type=book_ct,
            codename='change_book'
        )
        cls.change_user.user_permissions.add(change_permission)

        # Create test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book = Book.objects.create(name='Test Book')

    def setUp(self):
        self.factory = RequestFactory()
        self.site = AdminSite()

    def test_auto_created_m2m_inline_view_only_permission(self):
        """
        Test that users with only view permission cannot add/change/delete
        ManyToMany relationships through auto-created intermediate models.
        """
        from django.contrib.admin import TabularInline

        class BookInline(TabularInline):
            model = Author.books.through

        # Create an instance of the inline
        inline = BookInline(Author, self.site)

        # Create a request with the view-only user
        request = self.factory.get('/')
        request.user = self.view_only_user

        # Check permissions
        has_add = inline.has_add_permission(request, self.author)
        has_change = inline.has_change_permission(request, self.author)
        has_delete = inline.has_delete_permission(request, self.author)
        has_view = inline.has_view_permission(request, self.author)

        # User should have view permission
        self.assertTrue(has_view,
            "User with view permission should have view permission on inline")

        # User should NOT have add, change, or delete permissions
        self.assertFalse(has_add,
            "User with only view permission should NOT have add permission on inline")
        self.assertFalse(has_change,
            "User with only view permission should NOT have change permission on inline")
        self.assertFalse(has_delete,
            "User with only view permission should NOT have delete permission on inline")

    def test_auto_created_m2m_inline_change_permission(self):
        """
        Test that users with change permission can add/change/delete
        ManyToMany relationships through auto-created intermediate models.
        """
        from django.contrib.admin import TabularInline

        class BookInline(TabularInline):
            model = Author.books.through

        # Create an instance of the inline
        inline = BookInline(Author, self.site)

        # Create a request with the change user
        request = self.factory.get('/')
        request.user = self.change_user

        # Check permissions
        has_add = inline.has_add_permission(request, self.author)
        has_change = inline.has_change_permission(request, self.author)
        has_delete = inline.has_delete_permission(request, self.author)
        has_view = inline.has_view_permission(request, self.author)

        # User should have all permissions
        self.assertTrue(has_view,
            "User with change permission should have view permission on inline")
        self.assertTrue(has_add,
            "User with change permission should have add permission on inline")
        self.assertTrue(has_change,
            "User with change permission should have change permission on inline")
        self.assertTrue(has_delete,
            "User with change permission should have delete permission on inline")

    def test_formset_max_num_with_view_only_permission(self):
        """
        Test that formset max_num is set to 0 when user has only view permission,
        preventing adding new relationships.
        """
        from django.contrib.admin import TabularInline, ModelAdmin

        class BookInline(TabularInline):
            model = Author.books.through

        class AuthorAdmin(ModelAdmin):
            inlines = [BookInline]

        # Register the admin
        admin = AuthorAdmin(Author, self.site)

        # Create a request with the view-only user
        request = self.factory.get('/')
        request.user = self.view_only_user

        # Get inline instances
        inline_instances = admin.get_inline_instances(request, self.author)

        # Should have one inline instance
        self.assertEqual(len(inline_instances), 1)

        # The inline should have max_num set to 0 (no new forms allowed)
        inline_instance = inline_instances[0]
        self.assertEqual(inline_instance.max_num, 0,
            "max_num should be 0 for view-only users to prevent adding relationships")

    def test_formset_max_num_with_change_permission(self):
        """
        Test that formset max_num is not restricted when user has change permission.
        """
        from django.contrib.admin import TabularInline, ModelAdmin

        class BookInline(TabularInline):
            model = Author.books.through

        class AuthorAdmin(ModelAdmin):
            inlines = [BookInline]

        # Register the admin
        admin = AuthorAdmin(Author, self.site)

        # Create a request with the change user
        request = self.factory.get('/')
        request.user = self.change_user

        # Get inline instances
        inline_instances = admin.get_inline_instances(request, self.author)

        # Should have one inline instance
        self.assertEqual(len(inline_instances), 1)

        # The inline should not have max_num restricted
        inline_instance = inline_instances[0]
        self.assertIsNone(inline_instance.max_num,
            "max_num should not be restricted for users with change permission")
