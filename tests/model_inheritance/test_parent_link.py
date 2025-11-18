"""
Test for parent_link detection with multiple OneToOneField references.
"""
from django.core.exceptions import ImproperlyConfigured
from django.db import models
from django.test import SimpleTestCase
from django.test.utils import isolate_apps


@isolate_apps('model_inheritance')
class ParentLinkDetectionTests(SimpleTestCase):
    """
    Test that parent_link=True is correctly detected when there are multiple
    OneToOneField references to the same parent model.
    """

    def test_parent_link_with_additional_onetoone_field_order_1(self):
        """
        Test that having parent_link field defined before another OneToOneField
        to the same model works correctly.
        """
        class Document(models.Model):
            class Meta:
                app_label = 'model_inheritance'

        class Picking(Document):
            # This is the parent_link field
            document_ptr = models.OneToOneField(
                Document,
                on_delete=models.CASCADE,
                parent_link=True,
                related_name='+'
            )
            # This is an additional OneToOneField to the same model
            origin = models.OneToOneField(
                Document,
                related_name='picking',
                on_delete=models.PROTECT
            )

            class Meta:
                app_label = 'model_inheritance'

        # Should not raise any exception
        self.assertEqual(Picking._meta.pk.name, 'document_ptr')
        self.assertTrue(Picking._meta.pk.remote_field.parent_link)

    def test_parent_link_with_additional_onetoone_field_order_2(self):
        """
        Test that having parent_link field defined after another OneToOneField
        to the same model also works correctly (this is the reported bug).
        """
        class Document(models.Model):
            class Meta:
                app_label = 'model_inheritance'

        class Picking(Document):
            # This is an additional OneToOneField to the same model
            origin = models.OneToOneField(
                Document,
                related_name='picking',
                on_delete=models.PROTECT
            )
            # This is the parent_link field
            document_ptr = models.OneToOneField(
                Document,
                on_delete=models.CASCADE,
                parent_link=True,
                related_name='+'
            )

            class Meta:
                app_label = 'model_inheritance'

        # Should not raise any exception
        self.assertEqual(Picking._meta.pk.name, 'document_ptr')
        self.assertTrue(Picking._meta.pk.remote_field.parent_link)

    def test_missing_parent_link_auto_generated(self):
        """
        Test that if no parent_link field is provided, Django auto-generates one.
        """
        class Document(models.Model):
            class Meta:
                app_label = 'model_inheritance'

        class Picking(Document):
            # Additional OneToOneField without parent_link
            origin = models.OneToOneField(
                Document,
                related_name='picking',
                on_delete=models.PROTECT
            )

            class Meta:
                app_label = 'model_inheritance'

        # Django should auto-generate the document_ptr field as parent_link
        self.assertTrue(hasattr(Picking, 'document_ptr'))
        self.assertEqual(Picking._meta.pk.name, 'document_ptr')
        self.assertTrue(Picking._meta.pk.remote_field.parent_link)
