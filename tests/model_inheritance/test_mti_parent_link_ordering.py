"""
Test for Multi-Table Inheritance (MTI) parent link field ordering issue.

When a child model has multiple OneToOneField references to its parent model,
only one should be designated as the parent link (with parent_link=True).
The parent link detection should work correctly regardless of the field
definition order.
"""
from django.core.exceptions import ImproperlyConfigured
from django.db import models
from django.test import SimpleTestCase
from django.test.utils import isolate_apps


@isolate_apps('model_inheritance')
class MTIParentLinkOrderingTests(SimpleTestCase):
    """Test that parent_link detection works regardless of field order."""

    def test_parent_link_before_other_o2o(self):
        """
        Test when parent_link field is defined BEFORE other OneToOne to parent.
        This is the expected/working order.
        """
        class Document(models.Model):
            pass

        class Picking(Document):
            document_ptr = models.OneToOneField(
                Document,
                on_delete=models.CASCADE,
                parent_link=True,
                related_name='+'
            )
            origin = models.OneToOneField(
                Document,
                related_name='picking',
                on_delete=models.PROTECT
            )

        # Should not raise an exception
        self.assertIsNotNone(Picking._meta.parents)
        self.assertEqual(Picking._meta.parents[Document].name, 'document_ptr')
        self.assertTrue(Picking._meta.parents[Document].remote_field.parent_link)

    def test_parent_link_after_other_o2o(self):
        """
        Test when parent_link field is defined AFTER other OneToOne to parent.
        This currently fails but should work.
        """
        class Document(models.Model):
            pass

        # This should work but currently raises:
        # ImproperlyConfigured: Add parent_link=True to appname.Picking.origin.
        class Picking(Document):
            origin = models.OneToOneField(
                Document,
                related_name='picking',
                on_delete=models.PROTECT
            )
            document_ptr = models.OneToOneField(
                Document,
                on_delete=models.CASCADE,
                parent_link=True,
                related_name='+'
            )

        # Should not raise an exception
        self.assertIsNotNone(Picking._meta.parents)
        self.assertEqual(Picking._meta.parents[Document].name, 'document_ptr')
        self.assertTrue(Picking._meta.parents[Document].remote_field.parent_link)

    def test_multiple_o2o_without_explicit_parent_link(self):
        """
        When there are multiple OneToOne fields to parent without explicit
        parent_link=True, it should raise an error.
        """
        msg = 'Add parent_link=True to model_inheritance.Picking'
        with self.assertRaisesMessage(ImproperlyConfigured, msg):
            class Document(models.Model):
                pass

            class Picking(Document):
                origin = models.OneToOneField(
                    Document,
                    related_name='picking',
                    on_delete=models.PROTECT
                )
                other_doc = models.OneToOneField(
                    Document,
                    related_name='other_picking',
                    on_delete=models.PROTECT
                )
