"""
Tests for SimpleLazyObject with queries, particularly subquery annotations.
"""
from django.contrib.auth.models import User
from django.db.models import OuterRef, Subquery
from django.test import TestCase
from django.utils.functional import SimpleLazyObject

from .models import ObjectA, ObjectB, ObjectC


class SimpleLazyObjectTests(TestCase):
    """Tests for using SimpleLazyObject in query filters."""

    @classmethod
    def setUpTestData(cls):
        # Create test data
        cls.user = User.objects.create_user('testuser')
        cls.obj_a1 = ObjectA.objects.create()
        cls.obj_a2 = ObjectA.objects.create()
        cls.obj_b1 = ObjectB.objects.create(name='b1', objecta=cls.obj_a1, num=1)
        cls.obj_b2 = ObjectB.objects.create(name='b2', objecta=cls.obj_a2, num=2)
        cls.obj_c1 = ObjectC.objects.create(name='c1', objecta=cls.obj_a1, objectb=cls.obj_b1)
        cls.obj_c2 = ObjectC.objects.create(name='c2', objecta=cls.obj_a2, objectb=cls.obj_b2)

    def test_simple_lazy_object_in_filter(self):
        """Test that SimpleLazyObject works in a simple filter."""
        lazy_obj = SimpleLazyObject(lambda: self.obj_a1)
        result = ObjectB.objects.filter(objecta=lazy_obj)
        self.assertSequenceEqual(result, [self.obj_b1])

    def test_simple_lazy_object_with_subquery(self):
        """Test SimpleLazyObject with subquery annotation (regression test)."""
        # This is the test case from the bug report
        # Create a subquery that references a FK ID
        objecta_id_subquery = (
            ObjectB.objects.filter(objecta=OuterRef('pk'))
            .values('objecta_id')[:1]
        )

        # Use SimpleLazyObject wrapping the PK value
        lazy_pk = SimpleLazyObject(lambda: self.obj_a1.pk)
        result = ObjectA.objects.annotate(
            related_objecta_id=Subquery(objecta_id_subquery)
        ).filter(related_objecta_id=lazy_pk)

        self.assertSequenceEqual(result, [self.obj_a1])

    def test_simple_lazy_object_with_nested_subquery(self):
        """Test SimpleLazyObject with nested subquery annotation."""
        # More complex case: nested subquery with annotation
        objecta_id_from_c = (
            ObjectB.objects.filter(objecta=OuterRef('pk'))
            .annotate(objecta_id_from_c=Subquery(
                ObjectC.objects.filter(objectb=OuterRef('pk')).values('objecta_id')[:1]
            ))
            .values('objecta_id_from_c')[:1]
        )

        lazy_pk = SimpleLazyObject(lambda: self.obj_a1.pk)
        result = ObjectA.objects.annotate(
            nested_objecta_id=Subquery(objecta_id_from_c)
        ).filter(nested_objecta_id=lazy_pk)

        self.assertSequenceEqual(result, [self.obj_a1])

    def test_simple_lazy_object_pk_filter(self):
        """Test SimpleLazyObject with pk in filter."""
        lazy_pk = SimpleLazyObject(lambda: self.obj_a1.pk)
        result = ObjectA.objects.filter(pk=lazy_pk)
        self.assertSequenceEqual(result, [self.obj_a1])

    def test_simple_lazy_object_integer_field(self):
        """Test SimpleLazyObject with integer field."""
        lazy_num = SimpleLazyObject(lambda: 1)
        result = ObjectB.objects.filter(num=lazy_num)
        self.assertSequenceEqual(result, [self.obj_b1])
