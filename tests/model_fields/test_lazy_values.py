"""
Tests for lazy values (Promise and LazyObject) in field preparation.
"""
from django.db import models
from django.test import SimpleTestCase
from django.utils.functional import SimpleLazyObject, lazy
from django.utils.translation import gettext_lazy


class LazyFieldValueTests(SimpleTestCase):
    """
    Tests for handling of lazy values in field value preparation.
    """

    def test_integerfield_with_simplelazy_object(self):
        """
        IntegerField.get_prep_value should handle SimpleLazyObject.
        """
        field = models.IntegerField()
        lazy_value = SimpleLazyObject(lambda: 42)
        result = field.get_prep_value(lazy_value)
        self.assertEqual(result, 42)
        self.assertIsInstance(result, int)

    def test_integerfield_with_simplelazy_object_none(self):
        """
        IntegerField.get_prep_value should handle SimpleLazyObject wrapping None.
        """
        field = models.IntegerField(null=True)
        lazy_value = SimpleLazyObject(lambda: None)
        result = field.get_prep_value(lazy_value)
        self.assertIsNone(result)

    def test_charfield_with_simplelazy_object(self):
        """
        CharField.get_prep_value should handle SimpleLazyObject.
        """
        field = models.CharField(max_length=100)
        lazy_value = SimpleLazyObject(lambda: "test")
        result = field.get_prep_value(lazy_value)
        self.assertEqual(result, "test")
        self.assertIsInstance(result, str)

    def test_charfield_with_promise(self):
        """
        CharField.get_prep_value should handle Promise objects (gettext_lazy).
        """
        field = models.CharField(max_length=100)
        lazy_value = gettext_lazy("test")
        result = field.get_prep_value(lazy_value)
        # Result should be the actual string, not a Promise
        self.assertNotEqual(type(result).__name__, 'Promise')

    def test_booleanfield_with_simplelazy_object(self):
        """
        BooleanField.get_prep_value should handle SimpleLazyObject.
        """
        field = models.BooleanField()
        lazy_value = SimpleLazyObject(lambda: True)
        result = field.get_prep_value(lazy_value)
        self.assertTrue(result)

    def test_foreignkey_with_simplelazy_object(self):
        """
        ForeignKey.get_prep_value should handle SimpleLazyObject wrapping an ID.
        """
        # Create a simple model for testing
        class DummyModel(models.Model):
            class Meta:
                app_label = 'test'

        field = models.ForeignKey(DummyModel, on_delete=models.CASCADE)
        lazy_value = SimpleLazyObject(lambda: 123)
        result = field.get_prep_value(lazy_value)
        self.assertEqual(result, 123)

    def test_nested_simplelazy_object(self):
        """
        Test SimpleLazyObject wrapping another SimpleLazyObject.
        """
        field = models.IntegerField()
        inner_lazy = SimpleLazyObject(lambda: 42)
        outer_lazy = SimpleLazyObject(lambda: inner_lazy)
        result = field.get_prep_value(outer_lazy)
        # After unwrapping outer, we should get inner SimpleLazyObject,
        # which should also be unwrapped when converted to int
        self.assertEqual(result, 42)
