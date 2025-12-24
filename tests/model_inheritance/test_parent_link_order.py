"""
Test for MTI parent_link ordering issue.
Regression test for ticket where pk setup gets confused by multiple
OneToOne references to the parent model.
"""
from django.core.exceptions import ImproperlyConfigured
from django.db import models
from django.test import SimpleTestCase
from django.test.utils import isolate_apps


@isolate_apps('model_inheritance')
class MTIParentLinkOrderTests(SimpleTestCase):
    """
    Test that parent_link=True field is correctly identified regardless
    of field declaration order.
    """

    def test_parent_link_before_other_o2o_field(self):
        """
        Test that parent_link field works when declared BEFORE other
        OneToOneField to the same parent.
        Regression test for issue where field order affected parent_link detection.
        """
        class Document(models.Model):
            class Meta:
                app_label = 'model_inheritance'

        # This should work: parent_link field comes first
        class Picking(Document):
            class Meta:
                app_label = 'model_inheritance'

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

        # Should not raise ImproperlyConfigured
        # The pk should be document_ptr, not origin
        self.assertEqual(Picking._meta.pk.name, 'document_ptr')
        self.assertTrue(Picking._meta.pk.remote_field.parent_link)

    def test_parent_link_after_other_o2o_field(self):
        """
        Test that parent_link field works when declared AFTER other
        OneToOneField to the same parent.
        Regression test for issue where field order affected parent_link detection.
        """
        class Document(models.Model):
            class Meta:
                app_label = 'model_inheritance'

        # This should also work: parent_link field comes second
        class Picking(Document):
            class Meta:
                app_label = 'model_inheritance'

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

        # Should not raise ImproperlyConfigured
        # The pk should be document_ptr, not origin
        self.assertEqual(Picking._meta.pk.name, 'document_ptr')
        self.assertTrue(Picking._meta.pk.remote_field.parent_link)

    def test_multiple_o2o_without_parent_link_raises(self):
        """
        Test that having multiple OneToOneField to parent without
        parent_link=True still raises an error.
        """
        with self.assertRaisesMessage(
            ImproperlyConfigured,
            'Add parent_link=True'
        ):
            class Document(models.Model):
                class Meta:
                    app_label = 'model_inheritance'

            class Picking(Document):
                class Meta:
                    app_label = 'model_inheritance'

                origin = models.OneToOneField(
                    Document,
                    related_name='picking',
                    on_delete=models.PROTECT
                )
                # This is another O2O to parent without parent_link=True
                another = models.OneToOneField(
                    Document,
                    related_name='another_picking',
                    on_delete=models.PROTECT
                )
