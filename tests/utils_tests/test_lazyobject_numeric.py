"""
Test numeric conversion methods for LazyObject and SimpleLazyObject.
"""
from django.test import SimpleTestCase
from django.utils.functional import LazyObject, SimpleLazyObject


class NumericConversionTestCase(SimpleTestCase):
    """Test that LazyObject supports numeric conversion methods."""

    def test_int_conversion(self):
        """Test __int__ method works correctly."""
        lazy_int = SimpleLazyObject(lambda: 42)
        self.assertEqual(int(lazy_int), 42)
        self.assertIsInstance(int(lazy_int), int)

    def test_float_conversion(self):
        """Test __float__ method works correctly."""
        lazy_float = SimpleLazyObject(lambda: 3.14)
        self.assertEqual(float(lazy_float), 3.14)
        self.assertIsInstance(float(lazy_float), float)

        # Test conversion from int to float
        lazy_int = SimpleLazyObject(lambda: 42)
        self.assertEqual(float(lazy_int), 42.0)
        self.assertIsInstance(float(lazy_int), float)

    def test_complex_conversion(self):
        """Test __complex__ method works correctly."""
        lazy_complex = SimpleLazyObject(lambda: 1 + 2j)
        self.assertEqual(complex(lazy_complex), 1 + 2j)
        self.assertIsInstance(complex(lazy_complex), complex)

        # Test conversion from int to complex
        lazy_int = SimpleLazyObject(lambda: 42)
        self.assertEqual(complex(lazy_int), 42 + 0j)
        self.assertIsInstance(complex(lazy_int), complex)

    def test_int_with_string(self):
        """Test __int__ with string values."""
        lazy_str = SimpleLazyObject(lambda: "123")
        self.assertEqual(int(lazy_str), 123)

    def test_float_with_string(self):
        """Test __float__ with string values."""
        lazy_str = SimpleLazyObject(lambda: "3.14")
        self.assertEqual(float(lazy_str), 3.14)

    def test_numeric_conversion_not_evaluated_early(self):
        """Test that numeric conversion doesn't evaluate until needed."""
        evaluated = []

        def setup_func():
            evaluated.append(True)
            return 42

        lazy_obj = SimpleLazyObject(setup_func)
        self.assertEqual(len(evaluated), 0)  # Not evaluated yet

        # Now convert to int, which should evaluate
        result = int(lazy_obj)
        self.assertEqual(result, 42)
        self.assertEqual(len(evaluated), 1)  # Now evaluated

        # Converting again should not re-evaluate (uses cached value)
        result2 = int(lazy_obj)
        self.assertEqual(result2, 42)
        self.assertEqual(len(evaluated), 1)  # Still only evaluated once
