"""
Test that users with only view permission cannot edit ManyToMany inlines.
"""
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from .admin import site as admin_site
from .models import Author, Book


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class TestManyToManyInlineViewPermission(TestCase):
    """
    Test that ManyToMany inlines respect view-only permissions.
    Regression test for: Admin inlines for auto-created ManyToManyFields
    are editable if the user only has the view permission.
    """
    factory = RequestFactory()

    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            username='super',
            email='super@example.com',
            password='secret'
        )
        # Create a user with only view permission for Book
        cls.view_only_user = User.objects.create_user(
            username='viewer',
            email='viewer@example.com',
            password='secret'
        )

        # Give view permission for Author and Book
        author_ct = ContentType.objects.get_for_model(Author)
        book_ct = ContentType.objects.get_for_model(Book)

        view_author_perm = Permission.objects.get(
            codename='view_author',
            content_type=author_ct
        )
        view_book_perm = Permission.objects.get(
            codename='view_book',
            content_type=book_ct
        )
        change_author_perm = Permission.objects.get(
            codename='change_author',
            content_type=author_ct
        )

        cls.view_only_user.user_permissions.add(
            view_author_perm,
            view_book_perm,
            change_author_perm  # Can change author, but only view books
        )

        # Create test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book1 = Book.objects.create(name='Book 1')
        cls.book2 = Book.objects.create(name='Book 2')
        cls.author.books.add(cls.book1)

    def test_view_only_user_cannot_add_m2m_inline(self):
        """
        Users with only view permission on the related model should not be
        able to add new ManyToMany relationships.
        """
        # Get the Author admin
        author_admin = admin_site._registry[Author]

        # Create a request from the view-only user
        request = self.factory.get('/')
        request.user = self.view_only_user

        # Get inline instances
        inline_instances = author_admin.get_inline_instances(request, self.author)

        # Should have one inline (for books)
        self.assertEqual(len(inline_instances), 1)
        inline = inline_instances[0]

        # Check that has_add_permission returns False
        self.assertFalse(
            inline.has_add_permission(request, self.author),
            "User with only view permission should not have add permission for M2M inline"
        )

        # Verify max_num is 0 (no new forms can be added)
        self.assertEqual(inline.max_num, 0)

    def test_view_only_user_cannot_change_m2m_inline(self):
        """
        Users with only view permission on the related model should not be
        able to change existing ManyToMany relationships.
        """
        # Get the Author admin
        author_admin = admin_site._registry[Author]

        # Create a request from the view-only user
        request = self.factory.get('/')
        request.user = self.view_only_user

        # Get inline instances
        inline_instances = author_admin.get_inline_instances(request, self.author)
        inline = inline_instances[0]

        # Check that has_change_permission returns False
        self.assertFalse(
            inline.has_change_permission(request, self.author),
            "User with only view permission should not have change permission for M2M inline"
        )

    def test_view_only_user_cannot_delete_m2m_inline(self):
        """
        Users with only view permission on the related model should not be
        able to delete ManyToMany relationships.
        """
        # Get the Author admin
        author_admin = admin_site._registry[Author]

        # Create a request from the view-only user
        request = self.factory.get('/')
        request.user = self.view_only_user

        # Get inline instances
        inline_instances = author_admin.get_inline_instances(request, self.author)
        inline = inline_instances[0]

        # Check that has_delete_permission returns False
        self.assertFalse(
            inline.has_delete_permission(request, self.author),
            "User with only view permission should not have delete permission for M2M inline"
        )

    def test_view_only_user_can_view_m2m_inline(self):
        """
        Users with view permission should be able to see the inline.
        """
        # Get the Author admin
        author_admin = admin_site._registry[Author]

        # Create a request from the view-only user
        request = self.factory.get('/')
        request.user = self.view_only_user

        # Get inline instances
        inline_instances = author_admin.get_inline_instances(request, self.author)
        inline = inline_instances[0]

        # Check that has_view_permission returns True
        self.assertTrue(
            inline.has_view_permission(request, self.author),
            "User with view permission should have view permission for M2M inline"
        )

    def test_superuser_has_all_permissions(self):
        """
        Superusers should have all permissions.
        """
        # Get the Author admin
        author_admin = admin_site._registry[Author]

        # Create a request from the superuser
        request = self.factory.get('/')
        request.user = self.superuser

        # Get inline instances
        inline_instances = author_admin.get_inline_instances(request, self.author)
        inline = inline_instances[0]

        # Check all permissions return True
        self.assertTrue(inline.has_add_permission(request, self.author))
        self.assertTrue(inline.has_change_permission(request, self.author))
        self.assertTrue(inline.has_delete_permission(request, self.author))
        self.assertTrue(inline.has_view_permission(request, self.author))

    def test_user_with_change_permission_can_edit(self):
        """
        Users with change permission on the related model should be able to
        edit ManyToMany relationships.
        """
        # Create a user with change permission for Book
        change_user = User.objects.create_user(
            username='changer',
            email='changer@example.com',
            password='secret'
        )

        author_ct = ContentType.objects.get_for_model(Author)
        book_ct = ContentType.objects.get_for_model(Book)

        change_author_perm = Permission.objects.get(
            codename='change_author',
            content_type=author_ct
        )
        change_book_perm = Permission.objects.get(
            codename='change_book',
            content_type=book_ct
        )

        change_user.user_permissions.add(change_author_perm, change_book_perm)

        # Get the Author admin
        author_admin = admin_site._registry[Author]

        # Create a request from the change user
        request = self.factory.get('/')
        request.user = change_user

        # Get inline instances
        inline_instances = author_admin.get_inline_instances(request, self.author)
        inline = inline_instances[0]

        # Check that all edit permissions return True
        self.assertTrue(inline.has_add_permission(request, self.author))
        self.assertTrue(inline.has_change_permission(request, self.author))
        self.assertTrue(inline.has_delete_permission(request, self.author))
