"""
Tests for models with fields named 'filterable' that should not collide with
Expression.filterable attribute.
"""
from django.db import NotSupportedError
from django.db.models import Window
from django.db.models.functions import DenseRank
from django.test import TestCase

from .models import ProductMetaData, ProductMetaDataType


class FilterableAttributeTests(TestCase):
    """
    Test that models with a field named 'filterable' do not incorrectly trigger
    NotSupportedError when used in filter() operations.

    Regression test for issue where check_filterable() was checking all objects
    for a 'filterable' attribute, not just Expression objects.
    """

    @classmethod
    def setUpTestData(cls):
        cls.metadata_type_filterable = ProductMetaDataType.objects.create(
            label="Brand",
            filterable=False  # This should not trigger NotSupportedError
        )
        cls.metadata_type_not_filterable = ProductMetaDataType.objects.create(
            label="Description",
            filterable=True
        )
        cls.metadata1 = ProductMetaData.objects.create(
            value="Nike",
            metadata_type=cls.metadata_type_filterable
        )
        cls.metadata2 = ProductMetaData.objects.create(
            value="Comfortable shoes",
            metadata_type=cls.metadata_type_not_filterable
        )

    def test_filter_with_model_instance_filterable_false(self):
        """
        Test filtering with a model instance that has filterable=False.
        This should work without raising NotSupportedError.
        """
        # This should not raise NotSupportedError even though
        # metadata_type_filterable.filterable == False
        qs = ProductMetaData.objects.filter(
            metadata_type=self.metadata_type_filterable
        )
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.metadata1)

    def test_filter_with_model_instance_filterable_true(self):
        """
        Test filtering with a model instance that has filterable=True.
        """
        qs = ProductMetaData.objects.filter(
            metadata_type=self.metadata_type_not_filterable
        )
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.metadata2)

    def test_filter_with_pk_and_filterable_false(self):
        """
        Test filtering with a primary key of a model that has filterable=False.
        """
        qs = ProductMetaData.objects.filter(
            metadata_type_id=self.metadata_type_filterable.pk
        )
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.metadata1)

    def test_filter_with_multiple_conditions(self):
        """
        Test filtering with multiple conditions including model with filterable field.
        """
        qs = ProductMetaData.objects.filter(
            value="Nike",
            metadata_type=self.metadata_type_filterable
        )
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.metadata1)

    def test_window_expression_still_raises_error(self):
        """
        Test that actual Window expressions with filterable=False still raise
        NotSupportedError as expected. This ensures the fix doesn't break the
        intended behavior.
        """
        # Annotate with a Window expression
        qs = ProductMetaData.objects.annotate(
            rank=Window(expression=DenseRank())
        )

        # Trying to filter on a Window expression should still raise NotSupportedError
        msg = 'Window is disallowed in the filter clause'
        with self.assertRaisesMessage(NotSupportedError, msg):
            qs.filter(rank__gte=1).count()
