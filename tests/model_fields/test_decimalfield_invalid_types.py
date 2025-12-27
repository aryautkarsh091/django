from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.test import TestCase


class DecimalFieldInvalidTypesTests(TestCase):
    """
    Tests for DecimalField.to_python() handling of invalid types.

    Regression test for issue where DecimalField.to_python() raised TypeError
    instead of ValidationError when passed dict, list, or other invalid types.
    """

    def test_to_python_raises_validation_error_for_dict(self):
        """to_python() should raise ValidationError, not TypeError, for dict values."""
        f = models.DecimalField(max_digits=10, decimal_places=2)
        with self.assertRaises(ValidationError):
            f.to_python({'key': 'value'})

    def test_to_python_raises_validation_error_for_list(self):
        """to_python() should raise ValidationError, not ValueError, for list values."""
        f = models.DecimalField(max_digits=10, decimal_places=2)
        with self.assertRaises(ValidationError):
            f.to_python([1, 2, 3])

    def test_to_python_raises_validation_error_for_set(self):
        """to_python() should raise ValidationError for set values."""
        f = models.DecimalField(max_digits=10, decimal_places=2)
        with self.assertRaises(ValidationError):
            f.to_python({1, 2, 3})

    def test_to_python_raises_validation_error_for_tuple(self):
        """to_python() should raise ValidationError for tuple values."""
        f = models.DecimalField(max_digits=10, decimal_places=2)
        with self.assertRaises(ValidationError):
            f.to_python((1, 2, 3))

    def test_to_python_valid_values_still_work(self):
        """Ensure fix doesn't break valid value handling."""
        f = models.DecimalField(max_digits=10, decimal_places=2)
        self.assertEqual(f.to_python('3.14'), Decimal('3.14'))
        self.assertEqual(f.to_python(42), Decimal('42'))
        self.assertEqual(f.to_python(2.5), Decimal('2.50'))
        self.assertIsNone(f.to_python(None))
