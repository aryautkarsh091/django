"""
Test for the bug where a model with a field named 'filterable' raises NotSupportedError.
"""
from django.db import NotSupportedError, models
from django.db.models import F, Window
from django.db.models.functions import RowNumber
from django.test import TestCase


class ModelWithFilterableField(models.Model):
    """Model with a field named 'filterable'."""
    name = models.CharField(max_length=100)
    filterable = models.BooleanField(default=False)

    class Meta:
        app_label = 'queries'


class RelatedModel(models.Model):
    """Model with a foreign key to ModelWithFilterableField."""
    value = models.TextField()
    metadata_type = models.ForeignKey(
        ModelWithFilterableField,
        on_delete=models.CASCADE
    )

    class Meta:
        app_label = 'queries'


class FilterableFieldTests(TestCase):
    """
    Test that models with a field named 'filterable' can be used in filters.

    Regression test for the bug where check_filterable() incorrectly reads
    the 'filterable' model field value instead of checking the expression's
    filterable attribute.
    """

    @classmethod
    def setUpTestData(cls):
        cls.metadata_type = ModelWithFilterableField.objects.create(
            name="Test Type",
            filterable=False  # This should not cause issues
        )
        cls.related = RelatedModel.objects.create(
            value="Test Value",
            metadata_type=cls.metadata_type
        )

    def test_filter_with_filterable_field_false(self):
        """
        Test filtering with a model instance that has filterable=False as a field value.

        This should work because the 'filterable' field on the model instance
        should not be confused with the 'filterable' attribute on expressions.
        """
        # This should not raise NotSupportedError
        qs = RelatedModel.objects.filter(
            value="Test Value",
            metadata_type=self.metadata_type
        )
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.related)

    def test_filter_with_filterable_field_true(self):
        """Test filtering with a model instance that has filterable=True as a field value."""
        metadata_type_true = ModelWithFilterableField.objects.create(
            name="True Type",
            filterable=True
        )
        related_true = RelatedModel.objects.create(
            value="True Value",
            metadata_type=metadata_type_true
        )

        qs = RelatedModel.objects.filter(
            value="True Value",
            metadata_type=metadata_type_true
        )
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), related_true)

    def test_filter_by_filterable_field_value(self):
        """Test that we can filter by the filterable field itself."""
        ModelWithFilterableField.objects.create(
            name="Filterable True",
            filterable=True
        )

        # Filter where filterable=False
        qs_false = ModelWithFilterableField.objects.filter(filterable=False)
        self.assertEqual(qs_false.count(), 1)
        self.assertEqual(qs_false.first().name, "Test Type")

        # Filter where filterable=True
        qs_true = ModelWithFilterableField.objects.filter(filterable=True)
        self.assertEqual(qs_true.count(), 1)
        self.assertEqual(qs_true.first().name, "Filterable True")

    def test_window_expression_still_raises_error(self):
        """
        Test that Window expressions still raise NotSupportedError in filters.

        This ensures our fix doesn't break the original purpose of check_filterable.
        """
        # Window expressions have filterable=False and should still be rejected
        with self.assertRaises(NotSupportedError) as cm:
            list(ModelWithFilterableField.objects.filter(
                name=Window(
                    expression=RowNumber(),
                    order_by=F('name').asc()
                )
            ))

        self.assertIn('Window', str(cm.exception))
        self.assertIn('disallowed in the filter clause', str(cm.exception))

    def test_filter_with_related_lookup(self):
        """
        Test filtering with related lookups where the related model has a filterable field.
        """
        # Create additional test data
        metadata_lookup = ModelWithFilterableField.objects.create(
            name="Lookup Type",
            filterable=False
        )
        related_lookup = RelatedModel.objects.create(
            value="Lookup Value",
            metadata_type=metadata_lookup
        )

        # Test related lookup - should work fine
        qs = RelatedModel.objects.filter(metadata_type__name="Lookup Type")
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), related_lookup)

        # Test related lookup with filterable field
        qs = RelatedModel.objects.filter(metadata_type__filterable=False)
        self.assertIn(related_lookup, qs)

    def test_filter_with_q_objects(self):
        """Test that Q objects work with models that have filterable fields."""
        from django.db.models import Q

        metadata_q = ModelWithFilterableField.objects.create(
            name="Q Type",
            filterable=True
        )
        related_q = RelatedModel.objects.create(
            value="Q Value",
            metadata_type=metadata_q
        )

        # Test Q objects with filterable field value
        qs = RelatedModel.objects.filter(
            Q(metadata_type=metadata_q) | Q(value="Other")
        )
        self.assertIn(related_q, qs)
