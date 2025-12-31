"""
Test for issue where admin inlines for auto-created ManyToManyFields are
editable if the user only has the view permission.
"""
from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings

from .admin import BookInline
from .models import Author, Book


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class ManyToManyViewPermissionTests(TestCase):
    """
    Tests for ManyToMany inline permissions with view-only users.
    """

    @classmethod
    def setUpTestData(cls):
        cls.factory = RequestFactory()
        cls.site = AdminSite()

    def setUp(self):
        # Create a user with only view permissions
        self.user = User.objects.create_user('viewer', 'viewer@example.com', 'password')

        # Get content types
        author_ct = ContentType.objects.get_for_model(Author)
        book_ct = ContentType.objects.get_for_model(Book)

        # Give the user view permissions only
        view_author_perm = Permission.objects.get(
            content_type=author_ct,
            codename='view_author'
        )
        view_book_perm = Permission.objects.get(
            content_type=book_ct,
            codename='view_book'
        )

        self.user.user_permissions.add(view_author_perm, view_book_perm)
        self.user = User.objects.get(pk=self.user.pk)  # Refresh to load permissions

        # Create test data
        self.author = Author.objects.create(name='Test Author')
        self.book = Book.objects.create(name='Test Book')
        self.author.books.add(self.book)

    def test_inline_has_view_permission_with_view_only_user(self):
        """
        Users with only view permission should be able to view the inline.
        """
        request = self.factory.get('/')
        request.user = self.user

        inline = BookInline(Author, self.site)

        self.assertTrue(inline.has_view_permission(request, self.author))

    def test_inline_has_add_permission_with_view_only_user(self):
        """
        Users with only view permission should NOT be able to add to the inline.
        """
        request = self.factory.get('/')
        request.user = self.user

        inline = BookInline(Author, self.site)

        # This should return False for view-only users
        self.assertFalse(inline.has_add_permission(request, self.author))

    def test_inline_has_change_permission_with_view_only_user(self):
        """
        Users with only view permission should NOT be able to change the inline.
        """
        request = self.factory.get('/')
        request.user = self.user

        inline = BookInline(Author, self.site)

        # This should return False for view-only users
        self.assertFalse(inline.has_change_permission(request, self.author))

    def test_inline_has_delete_permission_with_view_only_user(self):
        """
        Users with only view permission should NOT be able to delete from the inline.
        """
        request = self.factory.get('/')
        request.user = self.user

        inline = BookInline(Author, self.site)

        # This should return False for view-only users
        self.assertFalse(inline.has_delete_permission(request, self.author))

    def test_inline_with_change_permission_user(self):
        """
        Users with change permission should be able to add/change/delete the inline.
        """
        # Create a user with change permissions
        user_with_change = User.objects.create_user('changer', 'changer@example.com', 'password')

        author_ct = ContentType.objects.get_for_model(Author)
        book_ct = ContentType.objects.get_for_model(Book)

        change_author_perm = Permission.objects.get(
            content_type=author_ct,
            codename='change_author'
        )
        change_book_perm = Permission.objects.get(
            content_type=book_ct,
            codename='change_book'
        )

        user_with_change.user_permissions.add(change_author_perm, change_book_perm)
        user_with_change = User.objects.get(pk=user_with_change.pk)

        request = self.factory.get('/')
        request.user = user_with_change

        inline = BookInline(Author, self.site)

        # User with change permission should have add/change/delete permissions
        self.assertTrue(inline.has_add_permission(request, self.author))
        self.assertTrue(inline.has_change_permission(request, self.author))
        self.assertTrue(inline.has_delete_permission(request, self.author))
