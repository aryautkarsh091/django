from datetime import datetime

from django.core.exceptions import FieldError
from django.db.models import CharField, F, OuterRef, Q
from django.db.models.expressions import SimpleCol
from django.db.models.fields.related_lookups import RelatedIsNull
from django.db.models.functions import Lower
from django.db.models.lookups import Exact, GreaterThan, IsNull, LessThan
from django.db.models.sql.query import Query
from django.db.models.sql.where import OR
from django.test import SimpleTestCase
from django.test.utils import register_lookup

from .models import Author, Item, ObjectC, Ranking


class TestQuery(SimpleTestCase):
    def test_simple_query(self):
        query = Query(Author)
        where = query.build_where(Q(num__gt=2))
        lookup = where.children[0]
        self.assertIsInstance(lookup, GreaterThan)
        self.assertEqual(lookup.rhs, 2)
        self.assertEqual(lookup.lhs.target, Author._meta.get_field('num'))

    def test_simplecol_query(self):
        query = Query(Author)
        where = query.build_where(Q(num__gt=2, name__isnull=False) | Q(num__lt=F('id')))

        name_isnull_lookup, num_gt_lookup = where.children[0].children
        self.assertIsInstance(num_gt_lookup, GreaterThan)
        self.assertIsInstance(num_gt_lookup.lhs, SimpleCol)
        self.assertIsInstance(name_isnull_lookup, IsNull)
        self.assertIsInstance(name_isnull_lookup.lhs, SimpleCol)

        num_lt_lookup = where.children[1]
        self.assertIsInstance(num_lt_lookup, LessThan)
        self.assertIsInstance(num_lt_lookup.rhs, SimpleCol)
        self.assertIsInstance(num_lt_lookup.lhs, SimpleCol)

    def test_complex_query(self):
        query = Query(Author)
        where = query.build_where(Q(num__gt=2) | Q(num__lt=0))
        self.assertEqual(where.connector, OR)

        lookup = where.children[0]
        self.assertIsInstance(lookup, GreaterThan)
        self.assertEqual(lookup.rhs, 2)
        self.assertEqual(lookup.lhs.target, Author._meta.get_field('num'))

        lookup = where.children[1]
        self.assertIsInstance(lookup, LessThan)
        self.assertEqual(lookup.rhs, 0)
        self.assertEqual(lookup.lhs.target, Author._meta.get_field('num'))

    def test_multiple_fields(self):
        query = Query(Item)
        where = query.build_where(Q(modified__gt=F('created')))
        lookup = where.children[0]
        self.assertIsInstance(lookup, GreaterThan)
        self.assertIsInstance(lookup.rhs, SimpleCol)
        self.assertIsInstance(lookup.lhs, SimpleCol)
        self.assertEqual(lookup.rhs.target, Item._meta.get_field('created'))
        self.assertEqual(lookup.lhs.target, Item._meta.get_field('modified'))

    def test_transform(self):
        query = Query(Author)
        with register_lookup(CharField, Lower):
            where = query.build_where(~Q(name__lower='foo'))
        lookup = where.children[0]
        self.assertIsInstance(lookup, Exact)
        self.assertIsInstance(lookup.lhs, Lower)
        self.assertIsInstance(lookup.lhs.lhs, SimpleCol)
        self.assertEqual(lookup.lhs.lhs.target, Author._meta.get_field('name'))

    def test_negated_nullable(self):
        query = Query(Item)
        where = query.build_where(~Q(modified__lt=datetime(2017, 1, 1)))
        self.assertTrue(where.negated)
        lookup = where.children[0]
        self.assertIsInstance(lookup, LessThan)
        self.assertEqual(lookup.lhs.target, Item._meta.get_field('modified'))
        lookup = where.children[1]
        self.assertIsInstance(lookup, IsNull)
        self.assertEqual(lookup.lhs.target, Item._meta.get_field('modified'))

    def test_foreign_key(self):
        query = Query(Item)
        msg = 'Joined field references are not permitted in this query'
        with self.assertRaisesMessage(FieldError, msg):
            query.build_where(Q(creator__num__gt=2))

    def test_foreign_key_f(self):
        query = Query(Ranking)
        with self.assertRaises(FieldError):
            query.build_where(Q(rank__gt=F('author__num')))

    def test_foreign_key_exclusive(self):
        query = Query(ObjectC)
        where = query.build_where(Q(objecta=None) | Q(objectb=None))
        a_isnull = where.children[0]
        self.assertIsInstance(a_isnull, RelatedIsNull)
        self.assertIsInstance(a_isnull.lhs, SimpleCol)
        self.assertEqual(a_isnull.lhs.target, ObjectC._meta.get_field('objecta'))
        b_isnull = where.children[1]
        self.assertIsInstance(b_isnull, RelatedIsNull)
        self.assertIsInstance(b_isnull.lhs, SimpleCol)
        self.assertEqual(b_isnull.lhs.target, ObjectC._meta.get_field('objectb'))

    def test_clone_select_related(self):
        query = Query(Item)
        query.add_select_related(['creator'])
        clone = query.clone()
        clone.add_select_related(['note', 'creator__extra'])
        self.assertEqual(query.select_related, {'creator': {}})

    def test_resolve_lookup_value_preserves_list_type(self):
        """
        resolve_lookup_value() should preserve the type of the input iterable.
        Regression test for issue where lists were coerced to tuples,
        breaking field types that depend on exact type matching (e.g., PickledField).
        """
        query = Query(Author)
        # Test with list input - should remain a list
        list_value = [1, 2, 3]
        result = query.resolve_lookup_value(list_value, can_reuse=None, allow_joins=True, simple_col=False)
        self.assertIsInstance(result, list)
        self.assertEqual(result, [1, 2, 3])

        # Test with tuple input - should remain a tuple
        tuple_value = (1, 2, 3)
        result = query.resolve_lookup_value(tuple_value, can_reuse=None, allow_joins=True, simple_col=False)
        self.assertIsInstance(result, tuple)
        self.assertEqual(result, (1, 2, 3))

        # Test with list containing expressions - should remain a list after resolution
        list_with_f = [F('num'), 2, 3]
        result = query.resolve_lookup_value(list_with_f, can_reuse=None, allow_joins=True, simple_col=True)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 3)
        # First element should be resolved SimpleCol
        self.assertIsInstance(result[0], SimpleCol)
        self.assertEqual(result[1], 2)
        self.assertEqual(result[2], 3)

        # Test with tuple containing expressions - should remain a tuple after resolution
        tuple_with_f = (F('num'), 2, 3)
        result = query.resolve_lookup_value(tuple_with_f, can_reuse=None, allow_joins=True, simple_col=True)
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 3)
        # First element should be resolved SimpleCol
        self.assertIsInstance(result[0], SimpleCol)
        self.assertEqual(result[1], 2)
        self.assertEqual(result[2], 3)

    def test_resolve_lookup_value_with_outerref(self):
        """
        resolve_lookup_value() should correctly handle OuterRef expressions
        while preserving the input iterable type.
        Regression test for #30687.
        """
        query = Query(Author)
        # Test with tuple containing OuterRef (original fix for #30687)
        tuple_with_outerref = (OuterRef('name'), 'value')
        result = query.resolve_lookup_value(tuple_with_outerref, can_reuse=None, allow_joins=True, simple_col=False)
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 2)
        # OuterRef should be resolved
        self.assertNotIsInstance(result[0], OuterRef)
        self.assertEqual(result[1], 'value')

        # Test with list containing OuterRef (should preserve list type)
        list_with_outerref = [OuterRef('name'), 'value']
        result = query.resolve_lookup_value(list_with_outerref, can_reuse=None, allow_joins=True, simple_col=False)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 2)
        # OuterRef should be resolved
        self.assertNotIsInstance(result[0], OuterRef)
        self.assertEqual(result[1], 'value')
