"""
Tests for admin inline permissions, especially for auto-created ManyToMany through models.
"""
from django.contrib.admin import ModelAdmin, TabularInline
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings

from .admin import site as admin_site
from .models import Author, Book


class TestManyToManyInlinePermissions(TestCase):
    """
    Test that auto-created ManyToMany inline permissions work correctly.
    Regression test for: Admin inlines for auto-created ManyToManyFields are
    editable if the user only has the view permission.
    """

    @classmethod
    def setUpTestData(cls):
        cls.factory = RequestFactory()

        # Create test user with only view permission for Book
        cls.view_only_user = User.objects.create_user(
            username='view_only',
            password='secret'
        )

        # Grant view and change permissions for Author
        author_ct = ContentType.objects.get_for_model(Author)
        view_author_perm = Permission.objects.get(
            content_type=author_ct,
            codename='view_author'
        )
        change_author_perm = Permission.objects.get(
            content_type=author_ct,
            codename='change_author'
        )
        cls.view_only_user.user_permissions.add(view_author_perm, change_author_perm)

        # Grant only view permission for Book
        book_ct = ContentType.objects.get_for_model(Book)
        view_book_perm = Permission.objects.get(
            content_type=book_ct,
            codename='view_book'
        )
        cls.view_only_user.user_permissions.add(view_book_perm)

        # Create test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book1 = Book.objects.create(name='Book 1')
        cls.book2 = Book.objects.create(name='Book 2')
        cls.author.books.add(cls.book1)

    def test_auto_created_m2m_inline_has_add_permission_with_view_only(self):
        """
        InlineModelAdmin.has_add_permission() for auto-created M2M through models
        should return False when user only has view permission on the related model.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        # Get the inline admin for Author.books.through
        author_admin = admin_site._registry[Author]
        book_inline = author_admin.inlines[0](Author, admin_site)

        # User should not have add permission for the through model
        self.assertFalse(
            book_inline.has_add_permission(request, self.author),
            "User with only view permission should not be able to add M2M relationships"
        )

    def test_auto_created_m2m_inline_has_change_permission_with_view_only(self):
        """
        InlineModelAdmin.has_change_permission() for auto-created M2M through models
        should return False when user only has view permission on the related model.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        # Get the inline admin for Author.books.through
        author_admin = admin_site._registry[Author]
        book_inline = author_admin.inlines[0](Author, admin_site)

        # User should not have change permission for the through model
        self.assertFalse(
            book_inline.has_change_permission(request, self.author),
            "User with only view permission should not be able to change M2M relationships"
        )

    def test_auto_created_m2m_inline_has_delete_permission_with_view_only(self):
        """
        InlineModelAdmin.has_delete_permission() for auto-created M2M through models
        should return False when user only has view permission on the related model.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        # Get the inline admin for Author.books.through
        author_admin = admin_site._registry[Author]
        book_inline = author_admin.inlines[0](Author, admin_site)

        # User should not have delete permission for the through model
        self.assertFalse(
            book_inline.has_delete_permission(request, self.author),
            "User with only view permission should not be able to delete M2M relationships"
        )

    def test_auto_created_m2m_inline_has_view_permission_with_view_only(self):
        """
        InlineModelAdmin.has_view_permission() for auto-created M2M through models
        should return True when user has view permission on the related model.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        # Get the inline admin for Author.books.through
        author_admin = admin_site._registry[Author]
        book_inline = author_admin.inlines[0](Author, admin_site)

        # User should have view permission for the through model
        self.assertTrue(
            book_inline.has_view_permission(request, self.author),
            "User with view permission should be able to view M2M relationships"
        )
