"""
Test for the exact scenario described in the issue:
Users with view-only permissions should not be able to edit ManyToMany inlines.
"""
from django.contrib.admin import ModelAdmin, TabularInline
from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import Permission, User
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory, TestCase, override_settings

from .models import Author, Book


class ReportPhotoInlineModelAdmin(TabularInline):
    """Inline similar to the one described in the issue."""
    model = Author.books.through
    show_change_link = True


class AuthorAdminForTest(ModelAdmin):
    """ModelAdmin with the problematic inline."""
    inlines = [ReportPhotoInlineModelAdmin]


@override_settings(ROOT_URLCONF='admin_inlines.urls')
class IssueScenarioTest(TestCase):
    """
    Test the exact scenario from the issue report.
    """

    @classmethod
    def setUpTestData(cls):
        cls.factory = RequestFactory()
        cls.site = AdminSite()

    def setUp(self):
        # Create a user with only view permissions (as described in the issue)
        self.viewer = User.objects.create_user('viewer', 'viewer@example.com', 'password')

        # Get content types
        author_ct = ContentType.objects.get_for_model(Author)
        book_ct = ContentType.objects.get_for_model(Book)

        # Give the user view permissions only (as described in the issue)
        view_author_perm = Permission.objects.get(
            content_type=author_ct,
            codename='view_author'
        )
        view_book_perm = Permission.objects.get(
            content_type=book_ct,
            codename='view_book'
        )

        self.viewer.user_permissions.add(view_author_perm, view_book_perm)
        self.viewer = User.objects.get(pk=self.viewer.pk)

        # Create test data
        self.author = Author.objects.create(name='Test Author')
        self.book = Book.objects.create(name='Test Book')
        self.author.books.add(self.book)

    def test_view_only_user_cannot_add_or_remove_m2m_items(self):
        """
        Users with view-only permissions should NOT be able to add or remove
        ManyToMany items, as was incorrectly allowed in the bug report.
        """
        request = self.factory.get('/')
        request.user = self.viewer

        inline = ReportPhotoInlineModelAdmin(Author, self.site)

        # The user should be able to view the inline
        self.assertTrue(
            inline.has_view_permission(request, self.author),
            "User with view permission should be able to view the inline"
        )

        # But should NOT be able to add items
        self.assertFalse(
            inline.has_add_permission(request, self.author),
            "User with only view permission should NOT be able to add items (BUG WAS HERE)"
        )

        # And should NOT be able to change items
        self.assertFalse(
            inline.has_change_permission(request, self.author),
            "User with only view permission should NOT be able to change items (BUG WAS HERE)"
        )

        # And should NOT be able to delete/remove items
        self.assertFalse(
            inline.has_delete_permission(request, self.author),
            "User with only view permission should NOT be able to remove items (BUG WAS HERE)"
        )

    def test_inline_max_num_set_to_zero_by_modeladmin(self):
        """
        The ModelAdmin.get_inline_instances() should set max_num=0 when
        the user doesn't have add permission.
        """
        request = self.factory.get('/')
        request.user = self.viewer

        # Create the ModelAdmin with the inline
        model_admin = AuthorAdminForTest(Author, self.site)

        # Get inline instances - this is where max_num is set to 0
        inline_instances = model_admin.get_inline_instances(request, self.author)

        # There should be one inline
        self.assertEqual(len(inline_instances), 1)

        # The inline should have max_num set to 0 because the user lacks add permission
        inline = inline_instances[0]
        self.assertEqual(
            inline.max_num,
            0,
            "Inline max_num should be set to 0 when user lacks add permission"
        )
