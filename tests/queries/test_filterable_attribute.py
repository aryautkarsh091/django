"""
Regression tests for #31669 - Queryset should not raise NotSupportedError
when RHS has a filterable=False attribute.
"""
from django.test import TestCase

from .models import ProductMetaData, ProductMetaDataType


class FilterableAttributeTests(TestCase):
    """
    Test that filtering with model instances that have a 'filterable' attribute
    doesn't incorrectly trigger NotSupportedError.
    """

    @classmethod
    def setUpTestData(cls):
        # Create a metadata type with filterable=False
        cls.brand_metadata = ProductMetaDataType.objects.create(
            label="Brand",
            filterable=False
        )
        cls.size_metadata = ProductMetaDataType.objects.create(
            label="Size",
            filterable=True
        )

        # Create some product metadata
        cls.product1 = ProductMetaData.objects.create(
            product_name="Product 1",
            value="Nike",
            metadata_type=cls.brand_metadata
        )
        cls.product2 = ProductMetaData.objects.create(
            product_name="Product 2",
            value="Adidas",
            metadata_type=cls.brand_metadata
        )
        cls.product3 = ProductMetaData.objects.create(
            product_name="Product 3",
            value="Large",
            metadata_type=cls.size_metadata
        )

    def test_filter_with_model_instance_having_filterable_false(self):
        """
        Filtering with a model instance that has filterable=False should work.
        The filterable attribute on models is unrelated to query expressions.
        """
        # This should not raise NotSupportedError
        qs = ProductMetaData.objects.filter(metadata_type=self.brand_metadata)
        self.assertEqual(qs.count(), 2)
        self.assertCountEqual(
            qs,
            [self.product1, self.product2],
        )

    def test_filter_with_model_instance_having_filterable_true(self):
        """
        Filtering with a model instance that has filterable=True should also work.
        """
        qs = ProductMetaData.objects.filter(metadata_type=self.size_metadata)
        self.assertEqual(qs.count(), 1)
        self.assertEqual(list(qs), [self.product3])

    def test_filter_with_value_and_model_instance(self):
        """
        Test combined filtering with value and model instance with filterable attribute.
        """
        qs = ProductMetaData.objects.filter(
            value="Nike",
            metadata_type=self.brand_metadata
        )
        self.assertEqual(qs.count(), 1)
        self.assertEqual(list(qs), [self.product1])

    def test_exclude_with_model_instance_having_filterable_false(self):
        """
        Test that exclude() also works with model instances having filterable attribute.
        """
        qs = ProductMetaData.objects.exclude(metadata_type=self.brand_metadata)
        self.assertEqual(qs.count(), 1)
        self.assertEqual(list(qs), [self.product3])

    def test_filter_with_pk_lookup(self):
        """
        Test filtering using pk lookup with model instance having filterable attribute.
        """
        qs = ProductMetaData.objects.filter(metadata_type__pk=self.brand_metadata.pk)
        self.assertEqual(qs.count(), 2)

    def test_filter_with_field_lookup(self):
        """
        Test filtering through related fields with filterable attribute.
        """
        qs = ProductMetaData.objects.filter(
            metadata_type__label="Brand",
            metadata_type__filterable=False
        )
        self.assertEqual(qs.count(), 2)
