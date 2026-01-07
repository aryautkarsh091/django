"""
Tests for ManyToManyField inline permissions.
Regression test for issue where auto-created ManyToManyFields are editable
if the user only has the view permission.
"""
from django.contrib.admin import ModelAdmin, TabularInline
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from .admin import site as admin_site
from .models import Author, Book


class PhotoInline(TabularInline):
    model = Author.books.through
    show_change_link = True
    extra = 1


class AuthorAdmin(ModelAdmin):
    inlines = [PhotoInline]


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class ManyToManyInlinePermissionTests(TestCase):
    """
    Test that inline permissions are correctly enforced for auto-created
    ManyToMany through models.
    """

    @classmethod
    def setUpTestData(cls):
        cls.factory = RequestFactory()

        # Create a superuser
        cls.superuser = User.objects.create_superuser(
            username='super',
            email='super@example.com',
            password='secret'
        )

        # Create a user with only view permission on Book
        cls.view_only_user = User.objects.create_user(
            username='viewonly',
            email='view@example.com',
            password='secret'
        )

        # Create a user with add permission on Book (but not change/delete)
        cls.add_only_user = User.objects.create_user(
            username='addonly',
            email='add@example.com',
            password='secret'
        )

        # Create a user with change permission on Book
        cls.change_user = User.objects.create_user(
            username='changeuser',
            email='change@example.com',
            password='secret'
        )

        # Create a user with delete permission on Book
        cls.delete_user = User.objects.create_user(
            username='deleteuser',
            email='delete@example.com',
            password='secret'
        )

        # Grant specific permissions
        book_content_type = ContentType.objects.get_for_model(Book)
        author_content_type = ContentType.objects.get_for_model(Author)

        # View only user - view permission on Book
        view_perm = Permission.objects.get(
            content_type=book_content_type,
            codename='view_book'
        )
        cls.view_only_user.user_permissions.add(view_perm)

        # Also need view permission on Author to access the page
        author_view_perm = Permission.objects.get(
            content_type=author_content_type,
            codename='view_author'
        )
        cls.view_only_user.user_permissions.add(author_view_perm)

        # Add only user - add permission on Book
        add_perm = Permission.objects.get(
            content_type=book_content_type,
            codename='add_book'
        )
        cls.add_only_user.user_permissions.add(add_perm)
        cls.add_only_user.user_permissions.add(author_view_perm)

        # Change user - change permission on Book
        change_perm = Permission.objects.get(
            content_type=book_content_type,
            codename='change_book'
        )
        cls.change_user.user_permissions.add(change_perm)
        cls.change_user.user_permissions.add(author_view_perm)

        # Delete user - delete permission on Book
        delete_perm = Permission.objects.get(
            content_type=book_content_type,
            codename='delete_book'
        )
        cls.delete_user.user_permissions.add(delete_perm)
        cls.delete_user.user_permissions.add(author_view_perm)

        # Create test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book1 = Book.objects.create(name='Book 1')
        cls.book2 = Book.objects.create(name='Book 2')
        cls.author.books.add(cls.book1)

    def setUp(self):
        # Register the admin if not already registered
        if not admin_site.is_registered(Author):
            admin_site.register(Author, AuthorAdmin)

    def tearDown(self):
        # Unregister to avoid conflicts
        if admin_site.is_registered(Author):
            admin_site.unregister(Author)

    def test_view_only_permission_inline_not_editable(self):
        """
        Users with only view permission should not be able to add, change, or
        delete items in the ManyToMany inline.
        """
        request = self.factory.get('/')
        request.user = self.view_only_user

        author_admin = AuthorAdmin(Author, admin_site)
        inline_instance = PhotoInline(Author, admin_site)

        # Check permissions
        self.assertTrue(inline_instance.has_view_permission(request, self.author))
        self.assertFalse(inline_instance.has_add_permission(request, self.author))
        self.assertFalse(inline_instance.has_change_permission(request, self.author))
        self.assertFalse(inline_instance.has_delete_permission(request, self.author))

    def test_add_permission_not_sufficient_for_m2m(self):
        """
        Users with only add permission on the related model should NOT be able
        to manage items in the ManyToMany inline. Change permission is required.
        """
        request = self.factory.get('/')
        request.user = self.add_only_user

        inline_instance = PhotoInline(Author, admin_site)

        # Check permissions - add permission alone is not sufficient for M2M
        self.assertFalse(inline_instance.has_add_permission(request, self.author))
        self.assertFalse(inline_instance.has_change_permission(request, self.author))
        self.assertFalse(inline_instance.has_delete_permission(request, self.author))

    def test_change_permission_allows_managing_m2m(self):
        """
        Users with change permission on the related model should be able to
        add, change, and delete items in the ManyToMany inline.
        """
        request = self.factory.get('/')
        request.user = self.change_user

        inline_instance = PhotoInline(Author, admin_site)

        # Check permissions - change permission grants all permissions for M2M
        self.assertTrue(inline_instance.has_change_permission(request, self.author))
        self.assertTrue(inline_instance.has_add_permission(request, self.author))
        self.assertTrue(inline_instance.has_delete_permission(request, self.author))

    def test_delete_permission_not_sufficient_for_m2m(self):
        """
        Users with only delete permission on the related model should NOT be
        able to manage items in the ManyToMany inline. Change permission is required.
        """
        request = self.factory.get('/')
        request.user = self.delete_user

        inline_instance = PhotoInline(Author, admin_site)

        # Check permissions - delete permission alone is not sufficient for M2M
        self.assertFalse(inline_instance.has_delete_permission(request, self.author))
        self.assertFalse(inline_instance.has_add_permission(request, self.author))
        self.assertFalse(inline_instance.has_change_permission(request, self.author))

    def test_superuser_has_all_permissions(self):
        """
        Superusers should have all permissions on the ManyToMany inline.
        """
        request = self.factory.get('/')
        request.user = self.superuser

        inline_instance = PhotoInline(Author, admin_site)

        # Check permissions
        self.assertTrue(inline_instance.has_view_permission(request, self.author))
        self.assertTrue(inline_instance.has_add_permission(request, self.author))
        self.assertTrue(inline_instance.has_change_permission(request, self.author))
        self.assertTrue(inline_instance.has_delete_permission(request, self.author))
