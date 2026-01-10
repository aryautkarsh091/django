"""
Integration test for ManyToMany inline view-only permissions.

This test simulates the exact scenario described in the bug report:
A user with only view permissions should not be able to modify ManyToMany inlines.
"""
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Author, Book


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class TestManyToManyViewOnlyInline(TestCase):
    """
    Test the bug fix for auto-created ManyToMany inline permissions.
    Regression test for ticket #31395.
    """

    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            username='super', email='super@example.com', password='secret'
        )

        # Create a user with only view permissions
        cls.view_user = User.objects.create_user(
            username='viewer', email='viewer@example.com', password='secret',
            is_staff=True  # Must be staff to access admin
        )

        # Add view permissions for both Author and Book
        author_ct = ContentType.objects.get_for_model(Author)
        book_ct = ContentType.objects.get_for_model(Book)

        view_author = Permission.objects.get(
            content_type=author_ct, codename='view_author'
        )
        view_book = Permission.objects.get(
            content_type=book_ct, codename='view_book'
        )

        cls.view_user.user_permissions.add(view_author, view_book)

        # Create test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book1 = Book.objects.create(name='Book 1')
        cls.book2 = Book.objects.create(name='Book 2')
        cls.author.books.add(cls.book1)

    def test_view_only_user_cannot_edit_m2m_inline(self):
        """
        A user with only view permission should see a read-only inline.
        The inline should not allow adding or removing books.
        """
        self.client.force_login(self.view_user)

        # Access the author change form
        url = reverse('admin:admin_inlines_author_change', args=[self.author.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        # The response should contain the inline formset
        inline_formsets = response.context['inline_admin_formsets']

        # Find the books inline (first inline)
        books_inline = inline_formsets[0]

        # Check that the inline has no add/change/delete permissions
        self.assertFalse(books_inline.has_add_permission,
                        "View-only user should not have add permission")
        self.assertFalse(books_inline.has_change_permission,
                        "View-only user should not have change permission")
        self.assertFalse(books_inline.has_delete_permission,
                        "View-only user should not have delete permission")
        self.assertTrue(books_inline.has_view_permission,
                       "View-only user should have view permission")

    def test_user_with_change_permission_can_edit_m2m_inline(self):
        """
        A user with change permission should be able to modify the inline.
        """
        # Add change permission
        book_ct = ContentType.objects.get_for_model(Book)
        change_book = Permission.objects.get(
            content_type=book_ct, codename='change_book'
        )
        self.view_user.user_permissions.add(change_book)

        # Re-login to clear permission cache
        self.client.logout()
        self.client.force_login(self.view_user)

        # Access the author change form
        url = reverse('admin:admin_inlines_author_change', args=[self.author.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        inline_formsets = response.context['inline_admin_formsets']
        books_inline = inline_formsets[0]

        # Check that the inline has all permissions
        self.assertTrue(books_inline.has_add_permission,
                       "User with change permission should have add permission")
        self.assertTrue(books_inline.has_change_permission,
                       "User with change permission should have change permission")
        self.assertTrue(books_inline.has_delete_permission,
                       "User with change permission should have delete permission")
        self.assertTrue(books_inline.has_view_permission,
                       "User with change permission should have view permission")

    def test_view_only_user_post_ignored(self):
        """
        A POST from a view-only user should not modify the M2M relationship.
        """
        self.client.force_login(self.view_user)

        # Try to add a book via POST
        url = reverse('admin:admin_inlines_author_change', args=[self.author.pk])

        # Get the initial form to get CSRF token and form data
        response = self.client.get(url)

        # Attempt to POST changes (trying to add book2)
        data = {
            'name': 'Test Author',
            'Author_books-TOTAL_FORMS': '2',
            'Author_books-INITIAL_FORMS': '1',
            'Author_books-MIN_NUM_FORMS': '0',
            'Author_books-MAX_NUM_FORMS': '1000',
            'Author_books-0-id': '',
            'Author_books-0-author': str(self.author.pk),
            'Author_books-0-book': str(self.book1.pk),
            'Author_books-1-id': '',
            'Author_books-1-author': str(self.author.pk),
            'Author_books-1-book': str(self.book2.pk),  # Trying to add this
            '_save': 'Save',
        }

        response = self.client.post(url, data, follow=True)

        # The relationship should remain unchanged
        # (The formset should bypass validation for view-only forms)
        self.assertEqual(self.author.books.count(), 1)
        self.assertEqual(self.author.books.first(), self.book1)
