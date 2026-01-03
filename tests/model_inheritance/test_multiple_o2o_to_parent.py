"""
Test for issue where multiple OneToOneFields to the parent model
cause ImproperlyConfigured error due to field order dependency.
"""
from django.core.exceptions import ImproperlyConfigured
from django.db import models
from django.test import SimpleTestCase


class MultipleOneToOneToParentTests(SimpleTestCase):
    """
    Test that having multiple OneToOneFields to the parent model works
    correctly, regardless of field order.
    """

    def test_parent_link_before_other_o2o(self):
        """
        Parent link field defined before other OneToOneField should work.
        """
        class DocumentBefore(models.Model):
            class Meta:
                app_label = 'model_inheritance'

        class PickingBefore(DocumentBefore):
            origin = models.OneToOneField(
                DocumentBefore,
                related_name='picking_before',
                on_delete=models.PROTECT
            )
            documentbefore_ptr = models.OneToOneField(
                DocumentBefore,
                on_delete=models.CASCADE,
                parent_link=True,
                related_name='+'
            )

            class Meta:
                app_label = 'model_inheritance'

        # Should not raise ImproperlyConfigured
        self.assertIsNotNone(PickingBefore._meta.parents)
        # The parent link should be the one with parent_link=True
        self.assertEqual(
            PickingBefore._meta.parents[DocumentBefore].name,
            'documentbefore_ptr'
        )

    def test_parent_link_after_other_o2o(self):
        """
        Parent link field defined after other OneToOneField should also work.
        This is the case that previously failed with ImproperlyConfigured.
        """
        class DocumentAfter(models.Model):
            class Meta:
                app_label = 'model_inheritance'

        class PickingAfter(DocumentAfter):
            documentafter_ptr = models.OneToOneField(
                DocumentAfter,
                on_delete=models.CASCADE,
                parent_link=True,
                related_name='+'
            )
            origin = models.OneToOneField(
                DocumentAfter,
                related_name='picking_after',
                on_delete=models.PROTECT
            )

            class Meta:
                app_label = 'model_inheritance'

        # Should not raise ImproperlyConfigured
        self.assertIsNotNone(PickingAfter._meta.parents)
        # The parent link should be the one with parent_link=True
        self.assertEqual(
            PickingAfter._meta.parents[DocumentAfter].name,
            'documentafter_ptr'
        )
