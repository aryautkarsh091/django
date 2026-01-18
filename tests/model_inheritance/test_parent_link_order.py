"""
Test case for parent_link detection with multiple OneToOneField references.
"""
from django.core.exceptions import ImproperlyConfigured
from django.db import models
from django.test import SimpleTestCase
from django.test.utils import isolate_apps


class MultipleOneToOneFieldParentLinkTests(SimpleTestCase):
    """
    Test that parent_link detection works correctly when there are multiple
    OneToOneField references to the same parent model, regardless of field
    declaration order.
    """

    @isolate_apps('model_inheritance')
    def test_parent_link_before_regular_onetoone(self):
        """
        Test that parent_link=True field works when declared before a regular
        OneToOneField to the same model.
        """
        class Document(models.Model):
            class Meta:
                app_label = 'model_inheritance'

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

            class Meta:
                app_label = 'model_inheritance'

        # Should not raise ImproperlyConfigured
        self.assertIn(Document, Picking._meta.parents)
        self.assertEqual(Picking._meta.parents[Document], Picking._meta.get_field('document_ptr'))
        self.assertEqual(Picking._meta.pk.name, 'document_ptr')

    @isolate_apps('model_inheritance')
    def test_parent_link_after_regular_onetoone(self):
        """
        Test that parent_link=True field works when declared after a regular
        OneToOneField to the same model.
        """
        class Document(models.Model):
            class Meta:
                app_label = 'model_inheritance'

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

            class Meta:
                app_label = 'model_inheritance'

        # Should not raise ImproperlyConfigured
        self.assertIn(Document, Picking._meta.parents)
        self.assertEqual(Picking._meta.parents[Document], Picking._meta.get_field('document_ptr'))
        self.assertEqual(Picking._meta.pk.name, 'document_ptr')
