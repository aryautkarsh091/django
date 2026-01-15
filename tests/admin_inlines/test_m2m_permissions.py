"""
Tests for M2M inline permissions with auto-created through models.
"""
from django.contrib.admin import ModelAdmin, TabularInline, site
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings

from .models import Author, Book


class BookInline(TabularInline):
    model = Author.books.through
    show_change_link = True


class AuthorAdmin(ModelAdmin):
    inlines = [BookInline]


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class ManyToManyInlinePermissionTests(TestCase):
    """
    Test that M2M inlines respect view-only permissions and don't allow
    editing when user only has view permission.
    """
    factory = RequestFactory()

    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            username='super', email='super@example.com', password='secret'
        )
        cls.view_only_user = User.objects.create_user(
            username='viewer', email='viewer@example.com', password='secret'
        )

        # Give view permission on Author and Book
        author_ct = ContentType.objects.get_for_model(Author)
        book_ct = ContentType.objects.get_for_model(Book)

        view_author_perm = Permission.objects.get(
            content_type=author_ct, codename='view_author'
        )
        view_book_perm = Permission.objects.get(
            content_type=book_ct, codename='view_book'
        )

        cls.view_only_user.user_permissions.add(view_author_perm, view_book_perm)

        cls.author = Author.objects.create(name='Test Author')
        cls.book = Book.objects.create(name='Test Book')

    def test_view_only_user_cannot_add_m2m_inline(self):
        """
        User with only view permission should not be able to add M2M relationships.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        inline = BookInline(Author, site)

        # has_add_permission should return False for view-only users
        # (currently returns True - this is the bug)
        self.assertFalse(
            inline.has_add_permission(request, self.author),
            "View-only user should not have add permission for M2M inline"
        )

    def test_view_only_user_cannot_change_m2m_inline(self):
        """
        User with only view permission should not be able to change M2M relationships.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        inline = BookInline(Author, site)

        # has_change_permission should return False for view-only users
        # (currently returns True - this is the bug)
        self.assertFalse(
            inline.has_change_permission(request, self.author),
            "View-only user should not have change permission for M2M inline"
        )

    def test_view_only_user_cannot_delete_m2m_inline(self):
        """
        User with only view permission should not be able to delete M2M relationships.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        inline = BookInline(Author, site)

        # has_delete_permission should return False for view-only users
        # (currently returns True - this is the bug)
        self.assertFalse(
            inline.has_delete_permission(request, self.author),
            "View-only user should not have delete permission for M2M inline"
        )

    def test_view_only_user_can_view_m2m_inline(self):
        """
        User with view permission should still be able to view M2M relationships.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        inline = BookInline(Author, site)

        # has_view_permission should return True for view-only users
        self.assertTrue(
            inline.has_view_permission(request, self.author),
            "View-only user should have view permission for M2M inline"
        )

    def test_superuser_has_all_permissions_m2m_inline(self):
        """
        Superuser should have all permissions for M2M relationships.
        """
        request = self.factory.get('/')
        request.user = self.superuser

        inline = BookInline(Author, site)

        self.assertTrue(inline.has_add_permission(request, self.author))
        self.assertTrue(inline.has_change_permission(request, self.author))
        self.assertTrue(inline.has_delete_permission(request, self.author))
        self.assertTrue(inline.has_view_permission(request, self.author))
