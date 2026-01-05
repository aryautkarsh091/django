"""
Integration test for auto-created ManyToMany inline permissions bug.
This test simulates the real-world scenario described in the bug report.
"""
from django.contrib.admin import ModelAdmin, TabularInline, site
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Author, Book


class BookInline(TabularInline):
    model = Author.books.through
    show_change_link = True


class AuthorAdmin(ModelAdmin):
    inlines = [BookInline]


# Register the admin
site.register(Author, AuthorAdmin)


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class TestManyToManyInlineIntegration(TestCase):
    """Integration test that ManyToMany inlines respect view-only permissions in the UI."""

    @classmethod
    def setUpTestData(cls):
        # Create a user with only view permission on Book
        cls.view_only_user = User.objects.create_user(
            username='viewonly',
            password='secret',
            is_staff=True
        )
        # Give the user view permission on Book (the related model)
        book_ct = ContentType.objects.get_for_model(Book)
        view_perm = Permission.objects.get(
            content_type=book_ct,
            codename='view_book'
        )
        cls.view_only_user.user_permissions.add(view_perm)

        # Give the user change permission on Author (the parent model)
        author_ct = ContentType.objects.get_for_model(Author)
        change_author_perm = Permission.objects.get(
            content_type=author_ct,
            codename='change_author'
        )
        cls.view_only_user.user_permissions.add(change_author_perm)

        # Create some test data
        cls.author = Author.objects.create(name='Test Author')
        cls.book1 = Book.objects.create(name='Book 1')
        cls.book2 = Book.objects.create(name='Book 2')
        cls.author.books.add(cls.book1, cls.book2)

        # Create a user with change permission on Book
        cls.change_user = User.objects.create_user(
            username='changeuser',
            password='secret',
            is_staff=True
        )
        change_perm = Permission.objects.get(
            content_type=book_ct,
            codename='change_book'
        )
        cls.change_user.user_permissions.add(change_perm, change_author_perm)

    def test_view_only_user_sees_readonly_inline(self):
        """
        User with only view permission should see the inline as read-only.
        The max_num should be 0 to prevent adding new items.
        """
        self.client.force_login(self.view_only_user)
        response = self.client.get(
            reverse('admin:admin_inlines_author_change', args=(self.author.pk,))
        )
        self.assertEqual(response.status_code, 200)

        # Check that the inline is present (user can view)
        inline_formsets = response.context['inline_admin_formsets']
        self.assertEqual(len(inline_formsets), 1)

        inline_formset = inline_formsets[0]
        # max_num should be 0, which means no new items can be added
        # This is set in get_inline_instances when has_add_permission returns False
        self.assertFalse(inline_formset.has_add_permission)
        self.assertFalse(inline_formset.has_change_permission)
        self.assertFalse(inline_formset.has_delete_permission)
        self.assertTrue(inline_formset.has_view_permission)

    def test_change_user_sees_editable_inline(self):
        """
        User with change permission should see the inline as editable.
        """
        self.client.force_login(self.change_user)
        response = self.client.get(
            reverse('admin:admin_inlines_author_change', args=(self.author.pk,))
        )
        self.assertEqual(response.status_code, 200)

        # Check that the inline is present and editable
        inline_formsets = response.context['inline_admin_formsets']
        self.assertEqual(len(inline_formsets), 1)

        inline_formset = inline_formsets[0]
        # User with change permission should be able to add, change, and delete
        self.assertTrue(inline_formset.has_add_permission)
        self.assertTrue(inline_formset.has_change_permission)
        self.assertTrue(inline_formset.has_delete_permission)
        self.assertTrue(inline_formset.has_view_permission)

    def test_view_only_user_inline_is_readonly_in_formset(self):
        """
        User with only view permission should have readonly inlines at the formset level.
        """
        self.client.force_login(self.view_only_user)
        response = self.client.get(
            reverse('admin:admin_inlines_author_change', args=(self.author.pk,))
        )
        self.assertEqual(response.status_code, 200)

        inline_formset = response.context['inline_admin_formsets'][0]

        # The formset should not be deletable for view-only users
        self.assertFalse(inline_formset.formset.can_delete)

        # Verify that the number of existing relations are shown
        # but no extra forms are provided for adding new ones
        self.assertEqual(len(inline_formset.formset.forms), 2)  # 2 existing books


# Cleanup - unregister to avoid affecting other tests
def tearDownModule():
    site.unregister(Author)
