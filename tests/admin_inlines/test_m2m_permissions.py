"""
Tests for admin inline permissions with auto-created ManyToManyField through models.
Regression test for issue where users with only view permission could edit M2M inlines.
"""
from django.contrib.admin import ModelAdmin, TabularInline
from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase

from .models import Author, Book


class AuthorBookInline(TabularInline):
    model = Author.books.through
    show_change_link = True


class AuthorAdmin(ModelAdmin):
    inlines = [AuthorBookInline]


class TestAutoCreatedManyToManyInlinePermissions(TestCase):
    """
    Test that auto-created ManyToMany through models respect proper permissions.
    Users with only view permission should NOT be able to add/change/delete
    relationships in the inline.
    """

    @classmethod
    def setUpTestData(cls):
        cls.factory = RequestFactory()
        cls.site = AdminSite()

        # Create test users
        cls.superuser = User.objects.create_superuser(
            username='super',
            email='super@example.com',
            password='secret'
        )

        cls.view_only_user = User.objects.create_user(
            username='viewer',
            email='viewer@example.com',
            password='secret'
        )

        cls.change_user = User.objects.create_user(
            username='changer',
            email='changer@example.com',
            password='secret'
        )

        # Get content types
        book_ct = ContentType.objects.get_for_model(Book)
        author_ct = ContentType.objects.get_for_model(Author)

        # Give view_only_user only view permissions
        view_book_perm = Permission.objects.get(
            content_type=book_ct,
            codename='view_book'
        )
        view_author_perm = Permission.objects.get(
            content_type=author_ct,
            codename='view_author'
        )
        cls.view_only_user.user_permissions.add(view_book_perm, view_author_perm)

        # Give change_user change permissions (which includes view)
        change_book_perm = Permission.objects.get(
            content_type=book_ct,
            codename='change_book'
        )
        change_author_perm = Permission.objects.get(
            content_type=author_ct,
            codename='change_author'
        )
        cls.change_user.user_permissions.add(change_book_perm, change_author_perm)

        # Create test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book = Book.objects.create(name='Test Book')

    def test_view_only_user_cannot_add_m2m_relationship(self):
        """
        A user with only view permission should not be able to add
        relationships in an auto-created M2M inline.
        """
        author_admin = AuthorAdmin(Author, self.site)
        inline = AuthorBookInline(Author, self.site)

        request = self.factory.get('/')
        request.user = self.view_only_user

        self.assertFalse(inline.has_add_permission(request, self.author))

    def test_view_only_user_cannot_change_m2m_relationship(self):
        """
        A user with only view permission should not be able to change
        relationships in an auto-created M2M inline.
        """
        inline = AuthorBookInline(Author, self.site)

        request = self.factory.get('/')
        request.user = self.view_only_user

        self.assertFalse(inline.has_change_permission(request, self.author))

    def test_view_only_user_cannot_delete_m2m_relationship(self):
        """
        A user with only view permission should not be able to delete
        relationships in an auto-created M2M inline.
        """
        inline = AuthorBookInline(Author, self.site)

        request = self.factory.get('/')
        request.user = self.view_only_user

        self.assertFalse(inline.has_delete_permission(request, self.author))

    def test_view_only_user_can_view_m2m_relationship(self):
        """
        A user with only view permission should still be able to view
        relationships in an auto-created M2M inline.
        """
        inline = AuthorBookInline(Author, self.site)

        request = self.factory.get('/')
        request.user = self.view_only_user

        self.assertTrue(inline.has_view_permission(request, self.author))

    def test_change_user_can_add_m2m_relationship(self):
        """
        A user with change permission should be able to add
        relationships in an auto-created M2M inline.
        """
        inline = AuthorBookInline(Author, self.site)

        request = self.factory.get('/')
        request.user = self.change_user

        self.assertTrue(inline.has_add_permission(request, self.author))

    def test_change_user_can_change_m2m_relationship(self):
        """
        A user with change permission should be able to change
        relationships in an auto-created M2M inline.
        """
        inline = AuthorBookInline(Author, self.site)

        request = self.factory.get('/')
        request.user = self.change_user

        self.assertTrue(inline.has_change_permission(request, self.author))

    def test_change_user_can_delete_m2m_relationship(self):
        """
        A user with change permission should be able to delete
        relationships in an auto-created M2M inline.
        """
        inline = AuthorBookInline(Author, self.site)

        request = self.factory.get('/')
        request.user = self.change_user

        self.assertTrue(inline.has_delete_permission(request, self.author))

    def test_superuser_has_all_permissions(self):
        """
        A superuser should have all permissions for auto-created M2M inlines.
        """
        inline = AuthorBookInline(Author, self.site)

        request = self.factory.get('/')
        request.user = self.superuser

        self.assertTrue(inline.has_add_permission(request, self.author))
        self.assertTrue(inline.has_change_permission(request, self.author))
        self.assertTrue(inline.has_delete_permission(request, self.author))
        self.assertTrue(inline.has_view_permission(request, self.author))
