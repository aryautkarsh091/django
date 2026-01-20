"""
Test for auto-created ManyToManyField inline permissions.
Regression test for issue where users with only view permission can edit
auto-created ManyToManyField inlines.
"""
from django.contrib.admin import ModelAdmin, TabularInline
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from .admin import site as admin_site, AuthorAdmin, BookInline
from .models import Author, Book


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class TestAutoCreatedM2MInlineViewPermission(TestCase):
    """
    Test that users with only view permission cannot edit auto-created
    ManyToManyField inlines.
    """

    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            username='super',
            email='super@example.com',
            password='secret'
        )
        cls.view_only_user = User.objects.create_user(
            username='viewonly',
            email='viewonly@example.com',
            password='secret'
        )

        # Give the view_only_user only view permissions
        author_ct = ContentType.objects.get_for_model(Author)
        book_ct = ContentType.objects.get_for_model(Book)

        view_author_perm = Permission.objects.get(
            content_type=author_ct,
            codename='view_author'
        )
        view_book_perm = Permission.objects.get(
            content_type=book_ct,
            codename='view_book'
        )

        cls.view_only_user.user_permissions.add(view_author_perm, view_book_perm)

        # Create test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book = Book.objects.create(name='Test Book')
        cls.author.books.add(cls.book)

    def test_view_only_user_cannot_add_m2m_inline(self):
        """
        Users with only view permission should not be able to add new
        relationships in auto-created M2M inlines.
        """
        factory = RequestFactory()
        request = factory.get('/fake-path')
        request.user = self.view_only_user

        author_admin = AuthorAdmin(Author, admin_site)
        inline_instance = author_admin.get_inline_instances(request, self.author)[0]

        # User should not have add permission for the auto-created through model
        has_add = inline_instance.has_add_permission(request, self.author)
        self.assertFalse(
            has_add,
            "View-only user should not have add permission for auto-created M2M inline"
        )

    def test_view_only_user_cannot_change_m2m_inline(self):
        """
        Users with only view permission should not be able to change existing
        relationships in auto-created M2M inlines.
        """
        factory = RequestFactory()
        request = factory.get('/fake-path')
        request.user = self.view_only_user

        author_admin = AuthorAdmin(Author, admin_site)
        inline_instance = author_admin.get_inline_instances(request, self.author)[0]

        # User should not have change permission for the auto-created through model
        has_change = inline_instance.has_change_permission(request, self.author)
        self.assertFalse(
            has_change,
            "View-only user should not have change permission for auto-created M2M inline"
        )

    def test_view_only_user_cannot_delete_m2m_inline(self):
        """
        Users with only view permission should not be able to delete
        relationships in auto-created M2M inlines.
        """
        factory = RequestFactory()
        request = factory.get('/fake-path')
        request.user = self.view_only_user

        author_admin = AuthorAdmin(Author, admin_site)
        inline_instance = author_admin.get_inline_instances(request, self.author)[0]

        # User should not have delete permission for the auto-created through model
        has_delete = inline_instance.has_delete_permission(request, self.author)
        self.assertFalse(
            has_delete,
            "View-only user should not have delete permission for auto-created M2M inline"
        )

    def test_view_only_user_has_view_permission(self):
        """
        Users with view permission should be able to view the inline.
        """
        factory = RequestFactory()
        request = factory.get('/fake-path')
        request.user = self.view_only_user

        author_admin = AuthorAdmin(Author, admin_site)
        inline_instance = author_admin.get_inline_instances(request, self.author)[0]

        # User should have view permission
        has_view = inline_instance.has_view_permission(request, self.author)
        self.assertTrue(
            has_view,
            "View-only user should have view permission for auto-created M2M inline"
        )

    def test_superuser_has_all_permissions(self):
        """
        Superusers should have all permissions for auto-created M2M inlines.
        """
        factory = RequestFactory()
        request = factory.get('/fake-path')
        request.user = self.superuser

        author_admin = AuthorAdmin(Author, admin_site)
        inline_instance = author_admin.get_inline_instances(request, self.author)[0]

        # Superuser should have all permissions
        self.assertTrue(inline_instance.has_add_permission(request, self.author))
        self.assertTrue(inline_instance.has_change_permission(request, self.author))
        self.assertTrue(inline_instance.has_delete_permission(request, self.author))
        self.assertTrue(inline_instance.has_view_permission(request, self.author))

    def test_inline_not_shown_to_view_only_user(self):
        """
        When a view-only user tries to access the change form, they should be
        redirected since they don't have change permission on the parent model.
        """
        self.client.force_login(self.view_only_user)
        response = self.client.get(
            reverse('admin:admin_inlines_author_change', args=(self.author.id,))
        )

        # The response should be a redirect (user doesn't have change permission on Author)
        # User only has view permission, not change permission
        self.assertEqual(response.status_code, 302)
