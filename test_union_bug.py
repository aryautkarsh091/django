"""
Test to reproduce union queryset ordering bug
"""
from django.test import TestCase
from tests.queries.models import Number


class UnionOrderingBugTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Create test data similar to the bug report
        Number.objects.bulk_create([
            Number(num=10),
            Number(num=11),
            Number(num=16),
            Number(num=17),
        ])

    def test_union_ordering_derived_queryset_bug(self):
        """
        Test that deriving a queryset from a union with ordering doesn't break
        the original queryset.

        This reproduces the bug reported in the ticket where:
        1. Create a union queryset with ordering
        2. Create a derived queryset with order_by() and values_list()
        3. Re-evaluate the original queryset - this should work but breaks
        """
        # Get the primary keys we'll use for filtering
        pks = list(Number.objects.values_list('pk', flat=True))
        pk_10_11 = [pk for pk, num in zip(pks, [10, 11, 16, 17]) if num in [10, 11]]
        pk_16_17 = [pk for pk, num in zip(pks, [10, 11, 16, 17]) if num in [16, 17]]

        # Create union with ordering
        qs = (
            Number.objects.filter(pk__in=pk_10_11)
            .union(Number.objects.filter(pk__in=pk_16_17))
            .order_by('num')
        )

        # Evaluate it once to ensure it works
        result1 = list(qs)
        self.assertEqual(len(result1), 4)

        # This causes re-evaluation of the original qs to break
        derived_qs = qs.order_by().values_list('pk', flat=True)
        list(derived_qs)  # Evaluate the derived queryset

        # Try to evaluate the original qs again - this should work
        result2 = list(qs)
        self.assertEqual(len(result2), 4)
        # Should return Number objects, not tuples
        self.assertIsInstance(result2[0], Number)
