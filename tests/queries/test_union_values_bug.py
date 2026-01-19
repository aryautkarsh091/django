"""
Test to reproduce the bug where composed queries cannot change
the list of columns when values()/values_list() is called multiple times.
"""
from django.test import TestCase

from .models import ReservedName


class UnionValuesBugTest(TestCase):
    """Test for bug where union queries don't update columns with multiple values_list() calls."""

    def test_union_values_list_column_change(self):
        """
        Test that calling values_list() multiple times with different columns
        on a union query properly updates the column list.

        This is a regression test for the bug where the second call to
        values_list() doesn't change the columns from the first call.
        """
        ReservedName.objects.create(name='a', order=2)
        qs1 = ReservedName.objects.all()

        # First call with two columns
        result1 = qs1.union(qs1).values_list('name', 'order').get()
        self.assertEqual(result1, ('a', 2))

        # Second call with only one column - this should return different columns!
        # BUG: Currently returns ('a', 2) instead of (2,)
        result2 = qs1.union(qs1).values_list('order').get()
        self.assertEqual(result2, (2,))

    def test_union_values_column_change(self):
        """
        Test that calling values() multiple times with different fields
        on a union query properly updates the field list.
        """
        ReservedName.objects.create(name='b', order=3)
        qs1 = ReservedName.objects.all()

        # First call with two fields
        result1 = qs1.union(qs1).values('name', 'order').get()
        self.assertEqual(result1, {'name': 'b', 'order': 3})

        # Second call with only one field - this should return different fields!
        result2 = qs1.union(qs1).values('order').get()
        self.assertEqual(result2, {'order': 3})
