"""
Tests for permissions on ManyToMany inline admin.
Regression test for bug where auto-created ManyToManyFields are editable
if the user only has view permission.
"""
from django.contrib.admin import ModelAdmin, TabularInline
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from .admin import site
from .models import Author, Book


class BookInline(TabularInline):
    model = Author.books.through
    show_change_link = True


class AuthorAdmin(ModelAdmin):
    inlines = [BookInline]


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class ManyToManyInlinePermissionsTests(TestCase):
    """
    Test that ManyToMany inlines for auto-created through models
    respect view-only permissions correctly.
    """

    @classmethod
    def setUpTestData(cls):
        cls.factory = RequestFactory()
        cls.superuser = User.objects.create_superuser(
            username='super',
            email='super@example.com',
            password='secret'
        )

        # Create a user with only view permission on Book
        cls.view_only_user = User.objects.create_user(
            username='viewonly',
            email='viewonly@example.com',
            password='secret'
        )

        # Give view permission on Book
        content_type = ContentType.objects.get_for_model(Book)
        view_permission = Permission.objects.get(
            content_type=content_type,
            codename='view_book'
        )
        cls.view_only_user.user_permissions.add(view_permission)

        # Create test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book = Book.objects.create(name='Test Book')
        cls.author.books.add(cls.book)

    def test_view_only_user_cannot_add_inline_m2m(self):
        """
        Users with only view permission should not be able to add
        items to ManyToMany inlines with auto-created through models.
        """
        admin = AuthorAdmin(Author, site)
        inline = BookInline(Author, site)
        request = self.factory.get('/')
        request.user = self.view_only_user

        # The inline should NOT have add permission
        self.assertFalse(inline.has_add_permission(request, self.author))

    def test_view_only_user_cannot_change_inline_m2m(self):
        """
        Users with only view permission should not be able to change
        items in ManyToMany inlines with auto-created through models.
        """
        inline = BookInline(Author, site)
        request = self.factory.get('/')
        request.user = self.view_only_user

        # The inline should NOT have change permission
        self.assertFalse(inline.has_change_permission(request, self.author))

    def test_view_only_user_cannot_delete_inline_m2m(self):
        """
        Users with only view permission should not be able to delete
        items from ManyToMany inlines with auto-created through models.
        """
        inline = BookInline(Author, site)
        request = self.factory.get('/')
        request.user = self.view_only_user

        # The inline should NOT have delete permission
        self.assertFalse(inline.has_delete_permission(request, self.author))

    def test_view_only_user_can_view_inline_m2m(self):
        """
        Users with only view permission should be able to view
        items in ManyToMany inlines with auto-created through models.
        """
        inline = BookInline(Author, site)
        request = self.factory.get('/')
        request.user = self.view_only_user

        # The inline SHOULD have view permission
        self.assertTrue(inline.has_view_permission(request, self.author))

    def test_superuser_has_all_permissions_inline_m2m(self):
        """
        Superusers should have all permissions on ManyToMany inlines.
        """
        inline = BookInline(Author, site)
        request = self.factory.get('/')
        request.user = self.superuser

        # Superuser should have all permissions
        self.assertTrue(inline.has_add_permission(request, self.author))
        self.assertTrue(inline.has_change_permission(request, self.author))
        self.assertTrue(inline.has_delete_permission(request, self.author))
        self.assertTrue(inline.has_view_permission(request, self.author))

    def test_user_with_change_permission_can_modify_inline_m2m(self):
        """
        Users with change permission should be able to add, change, and delete
        items in ManyToMany inlines with auto-created through models.
        """
        # Create a user with change permission on Book
        change_user = User.objects.create_user(
            username='changeuser',
            email='changeuser@example.com',
            password='secret'
        )
        content_type = ContentType.objects.get_for_model(Book)
        change_permission = Permission.objects.get(
            content_type=content_type,
            codename='change_book'
        )
        change_user.user_permissions.add(change_permission)

        inline = BookInline(Author, site)
        request = self.factory.get('/')
        request.user = change_user

        # The inline SHOULD have all modification permissions
        self.assertTrue(inline.has_add_permission(request, self.author))
        self.assertTrue(inline.has_change_permission(request, self.author))
        self.assertTrue(inline.has_delete_permission(request, self.author))
        self.assertTrue(inline.has_view_permission(request, self.author))

    def test_view_only_user_sees_readonly_inline_in_admin_view(self):
        """
        Integration test: Users with only view permission should see
        ManyToMany inline as read-only in the actual admin change view.
        """
        # Give view_only_user permission to view Author as well
        author_content_type = ContentType.objects.get_for_model(Author)
        view_author_permission = Permission.objects.get(
            content_type=author_content_type,
            codename='view_author'
        )
        self.view_only_user.user_permissions.add(view_author_permission)

        # User needs staff status to access admin
        self.view_only_user.is_staff = True
        self.view_only_user.save()

        self.client.force_login(self.view_only_user)
        response = self.client.get(
            reverse('admin:admin_inlines_author_change', args=(self.author.pk,))
        )

        self.assertEqual(response.status_code, 200)
        # Check that the inline formset has max_num=0 (which means add is disabled)
        inline_formset = response.context['inline_admin_formsets'][0]
        self.assertEqual(inline_formset.formset.max_num, 0)
        # Check that add, change, and delete permissions are False
        self.assertFalse(inline_formset.has_add_permission)
        self.assertFalse(inline_formset.has_change_permission)
        self.assertFalse(inline_formset.has_delete_permission)
        # But view permission should be True
        self.assertTrue(inline_formset.has_view_permission)
