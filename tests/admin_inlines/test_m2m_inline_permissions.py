"""
Regression tests for auto-created ManyToMany inline permissions.

Tests for the fix of a security issue where auto-created ManyToManyField
inlines were editable when the user only had view permission on the related model.

Related ticket: https://code.djangoproject.com/ticket/8060#comment:34
"""
from django.contrib.admin import ModelAdmin, TabularInline, site
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings

from .models import Author, Book


class AuthorBookInline(TabularInline):
    """Inline for the auto-created Author.books through model."""
    model = Author.books.through
    extra = 1


class AuthorAdmin(ModelAdmin):
    inlines = [AuthorBookInline]


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class ManyToManyInlinePermissionsTest(TestCase):
    """
    Test that auto-created ManyToMany inlines respect permissions correctly.
    """
    factory = RequestFactory()

    @classmethod
    def setUpTestData(cls):
        # Create test users
        cls.superuser = User.objects.create_superuser(
            username='super', email='super@example.com', password='secret'
        )

        # Create a user with view-only permission on Book
        cls.view_only_user = User.objects.create_user(
            username='viewer', email='viewer@example.com', password='secret'
        )

        # Create a user with change permission on Book
        cls.change_user = User.objects.create_user(
            username='changer', email='changer@example.com', password='secret'
        )

        # Get content types
        author_ct = ContentType.objects.get_for_model(Author)
        book_ct = ContentType.objects.get_for_model(Book)

        # Assign permissions
        # View-only user: change_author + view_book
        change_author_perm = Permission.objects.get(
            codename='change_author', content_type=author_ct
        )
        view_book_perm = Permission.objects.get(
            codename='view_book', content_type=book_ct
        )
        cls.view_only_user.user_permissions.add(change_author_perm, view_book_perm)

        # Change user: change_author + change_book
        change_book_perm = Permission.objects.get(
            codename='change_book', content_type=book_ct
        )
        cls.change_user.user_permissions.add(change_author_perm, change_book_perm)

        # Create test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book1 = Book.objects.create(name='Test Book 1')
        cls.book2 = Book.objects.create(name='Test Book 2')
        cls.author.books.add(cls.book1)

    def setUp(self):
        # Register the admin
        site.register(Author, AuthorAdmin)
        self.addCleanup(lambda: site.unregister(Author))

    def test_view_only_user_cannot_add_relationship(self):
        """
        A user with only view permission on the related model should not
        be able to add new relationships in the inline.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        author_admin = site._registry[Author]
        inline_instances = author_admin.get_inline_instances(request, self.author)

        self.assertEqual(len(inline_instances), 1)
        inline = inline_instances[0]

        self.assertFalse(
            inline.has_add_permission(request, self.author),
            "User with view-only permission should not have add permission on inline"
        )

    def test_view_only_user_cannot_change_relationship(self):
        """
        A user with only view permission on the related model should not
        be able to change relationships in the inline.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        author_admin = site._registry[Author]
        inline_instances = author_admin.get_inline_instances(request, self.author)

        self.assertEqual(len(inline_instances), 1)
        inline = inline_instances[0]

        self.assertFalse(
            inline.has_change_permission(request, self.author),
            "User with view-only permission should not have change permission on inline"
        )

    def test_view_only_user_cannot_delete_relationship(self):
        """
        A user with only view permission on the related model should not
        be able to delete relationships in the inline.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        author_admin = site._registry[Author]
        inline_instances = author_admin.get_inline_instances(request, self.author)

        self.assertEqual(len(inline_instances), 1)
        inline = inline_instances[0]

        self.assertFalse(
            inline.has_delete_permission(request, self.author),
            "User with view-only permission should not have delete permission on inline"
        )

    def test_view_only_user_can_view_relationship(self):
        """
        A user with view permission on the related model should be able
        to view relationships in the inline.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        author_admin = site._registry[Author]
        inline_instances = author_admin.get_inline_instances(request, self.author)

        self.assertEqual(len(inline_instances), 1)
        inline = inline_instances[0]

        self.assertTrue(
            inline.has_view_permission(request, self.author),
            "User with view permission should have view permission on inline"
        )

    def test_change_user_can_modify_relationship(self):
        """
        A user with change permission on the related model should be able
        to add/change/delete relationships in the inline.
        """
        request = self.factory.get('/')
        request.user = self.change_user

        author_admin = site._registry[Author]
        inline_instances = author_admin.get_inline_instances(request, self.author)

        self.assertEqual(len(inline_instances), 1)
        inline = inline_instances[0]

        self.assertTrue(
            inline.has_view_permission(request, self.author),
            "User with change permission should have view permission on inline"
        )
        self.assertTrue(
            inline.has_add_permission(request, self.author),
            "User with change permission should have add permission on inline"
        )
        self.assertTrue(
            inline.has_change_permission(request, self.author),
            "User with change permission should have change permission on inline"
        )
        self.assertTrue(
            inline.has_delete_permission(request, self.author),
            "User with change permission should have delete permission on inline"
        )

    def test_superuser_has_all_permissions(self):
        """
        A superuser should have all permissions on the inline.
        """
        request = self.factory.get('/')
        request.user = self.superuser

        author_admin = site._registry[Author]
        inline_instances = author_admin.get_inline_instances(request, self.author)

        self.assertEqual(len(inline_instances), 1)
        inline = inline_instances[0]

        self.assertTrue(inline.has_view_permission(request, self.author))
        self.assertTrue(inline.has_add_permission(request, self.author))
        self.assertTrue(inline.has_change_permission(request, self.author))
        self.assertTrue(inline.has_delete_permission(request, self.author))

    def test_inline_formset_respects_permissions(self):
        """
        The inline formset should respect the permission checks.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        author_admin = site._registry[Author]
        inline_instances = author_admin.get_inline_instances(request, self.author)
        inline = inline_instances[0]

        # Get the formset
        formset = inline.get_formset(request, self.author)

        # The formset's can_delete should be False for view-only users
        self.assertFalse(
            formset.can_delete,
            "Formset should not allow deletion for view-only users"
        )
