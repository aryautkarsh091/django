"""
Test for admin inlines with ManyToManyField and view-only permissions.
Regression test for https://code.djangoproject.com/ticket/8060#comment:34
"""

from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Author, Book


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class TestManyToManyInlineViewPermission(TestCase):
    """
    Test that users with only view permission on auto-created ManyToMany
    intermediate models cannot add/change/delete relationships.
    """

    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            username='super', email='super@example.com', password='secret'
        )

        # Create a user with only view permissions
        cls.view_only_user = User.objects.create_user(
            username='viewer', email='viewer@example.com', password='secret', is_staff=True
        )

        # Grant view and change permissions for Author (to access the page)
        # but only view permission for Book (the related model)
        author_ct = ContentType.objects.get_for_model(Author)
        book_ct = ContentType.objects.get_for_model(Book)

        view_author_perm = Permission.objects.get(
            content_type=author_ct, codename='view_author'
        )
        change_author_perm = Permission.objects.get(
            content_type=author_ct, codename='change_author'
        )
        view_book_perm = Permission.objects.get(
            content_type=book_ct, codename='view_book'
        )

        # Grant change permission on Author so user can access the change view,
        # but only view permission on Book to test the inline permissions
        cls.view_only_user.user_permissions.add(
            view_author_perm, change_author_perm, view_book_perm
        )

        # Create test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book1 = Book.objects.create(name='Book 1')
        cls.book2 = Book.objects.create(name='Book 2')
        cls.author.books.add(cls.book1)

    def test_view_only_user_cannot_add_m2m_relationship(self):
        """
        User with only view permission should not be able to add new M2M relationships.
        """
        self.client.force_login(self.view_only_user)

        # Get the change view for the author
        response = self.client.get(
            reverse('admin:admin_inlines_author_change', args=(self.author.id,))
        )

        # User should be able to access the page with view permission
        self.assertEqual(response.status_code, 200)

        # Check that the inline formset is in view-only mode
        inline_admin_formset = response.context['inline_admin_formsets'][0]

        # The user should not have add permission on the auto-created through model
        self.assertFalse(
            inline_admin_formset.has_add_permission,
            "User with only view permission should not have add permission on M2M inline"
        )

        # The user should not have change permission on the auto-created through model
        self.assertFalse(
            inline_admin_formset.has_change_permission,
            "User with only view permission should not have change permission on M2M inline"
        )

        # The user should not have delete permission on the auto-created through model
        self.assertFalse(
            inline_admin_formset.has_delete_permission,
            "User with only view permission should not have delete permission on M2M inline"
        )

        # The user should have view permission
        self.assertTrue(
            inline_admin_formset.has_view_permission,
            "User with view permission should have view permission on M2M inline"
        )

    def test_view_only_user_cannot_modify_m2m_relationships(self):
        """
        User with only view permission should not be able to modify M2M relationships via POST.
        """
        self.client.force_login(self.view_only_user)

        # Try to add a new relationship via POST
        data = {
            'name': 'Test Author',
            'Author_books-TOTAL_FORMS': '2',
            'Author_books-INITIAL_FORMS': '1',
            'Author_books-MIN_NUM_FORMS': '0',
            'Author_books-MAX_NUM_FORMS': '1000',
            'Author_books-0-id': str(self.author.books.through.objects.get(
                author=self.author, book=self.book1
            ).id),
            'Author_books-0-author': str(self.author.id),
            'Author_books-0-book': str(self.book1.id),
            'Author_books-1-author': str(self.author.id),
            'Author_books-1-book': str(self.book2.id),  # Trying to add book2
            '_save': 'Save',
        }

        response = self.client.post(
            reverse('admin:admin_inlines_author_change', args=(self.author.id,)),
            data
        )

        # The relationship should not have been added
        self.assertEqual(
            self.author.books.count(), 1,
            "User with only view permission should not be able to add M2M relationships"
        )
        self.assertIn(self.book1, self.author.books.all())
        self.assertNotIn(self.book2, self.author.books.all())

    def test_superuser_can_modify_m2m_relationships(self):
        """
        Superuser should be able to modify M2M relationships.
        """
        self.client.force_login(self.superuser)

        # Get the change view for the author
        response = self.client.get(
            reverse('admin:admin_inlines_author_change', args=(self.author.id,))
        )

        # Check that the inline formset allows editing
        inline_admin_formset = response.context['inline_admin_formsets'][0]

        self.assertTrue(inline_admin_formset.has_add_permission)
        self.assertTrue(inline_admin_formset.has_change_permission)
        self.assertTrue(inline_admin_formset.has_delete_permission)
