"""
Tests for model instances with 'filterable' field name that shouldn't
conflict with Django's internal use of the filterable attribute.
"""
from django.test import TestCase

from .models import ProductMetaData, ProductMetaDataType


class FilterableFieldTests(TestCase):
    """
    Test that model instances with a 'filterable' field can be used in
    filter() without raising NotSupportedError.

    Regression test for issue where Django's check_filterable() was incorrectly
    checking the 'filterable' field value on model instances instead of only
    checking Expression objects with filterable=False.
    """

    @classmethod
    def setUpTestData(cls):
        # Create metadata types with filterable field set to False
        cls.metadata_type_not_filterable = ProductMetaDataType.objects.create(
            label="Brand",
            filterable=False  # This should not cause issues
        )
        cls.metadata_type_filterable = ProductMetaDataType.objects.create(
            label="Category",
            filterable=True
        )

        # Create some product metadata
        ProductMetaData.objects.create(
            product_name="Product A",
            value="Nike",
            metadata_type=cls.metadata_type_not_filterable
        )
        ProductMetaData.objects.create(
            product_name="Product B",
            value="Adidas",
            metadata_type=cls.metadata_type_not_filterable
        )
        ProductMetaData.objects.create(
            product_name="Product C",
            value="Sports",
            metadata_type=cls.metadata_type_filterable
        )

    def test_filter_with_filterable_false_model(self):
        """
        Test that filtering with a model instance that has filterable=False
        field value doesn't raise NotSupportedError.
        """
        # This should not raise NotSupportedError even though
        # metadata_type_not_filterable.filterable == False
        result = ProductMetaData.objects.filter(
            metadata_type=self.metadata_type_not_filterable
        )
        self.assertEqual(result.count(), 2)

    def test_filter_with_filterable_true_model(self):
        """
        Test filtering with a model instance that has filterable=True.
        """
        result = ProductMetaData.objects.filter(
            metadata_type=self.metadata_type_filterable
        )
        self.assertEqual(result.count(), 1)

    def test_filter_with_value_and_filterable_false_model(self):
        """
        Test filtering with multiple conditions including a model with
        filterable=False field.
        """
        result = ProductMetaData.objects.filter(
            value="Nike",
            metadata_type=self.metadata_type_not_filterable
        )
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().product_name, "Product A")

    def test_exclude_with_filterable_false_model(self):
        """
        Test that exclude() also works with filterable=False model instances.
        """
        result = ProductMetaData.objects.exclude(
            metadata_type=self.metadata_type_not_filterable
        )
        self.assertEqual(result.count(), 1)
        self.assertEqual(result.first().metadata_type, self.metadata_type_filterable)

    def test_q_object_with_filterable_false_model(self):
        """
        Test that Q objects work with filterable=False model instances.
        """
        from django.db.models import Q

        result = ProductMetaData.objects.filter(
            Q(metadata_type=self.metadata_type_not_filterable) |
            Q(metadata_type=self.metadata_type_filterable)
        )
        self.assertEqual(result.count(), 3)
