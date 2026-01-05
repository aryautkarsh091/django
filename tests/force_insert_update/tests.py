from django.db import DatabaseError, IntegrityError, transaction
from django.test import TestCase

from .models import (
    Counter, Derived, InheritedCounter, Item, ProxyCounter, SubCounter,
    WithCustomPK,
)


class ForceTests(TestCase):
    def test_force_update(self):
        c = Counter.objects.create(name="one", value=1)

        # The normal case
        c.value = 2
        c.save()
        # Same thing, via an update
        c.value = 3
        c.save(force_update=True)

        # Won't work because force_update and force_insert are mutually
        # exclusive
        c.value = 4
        msg = 'Cannot force both insert and updating in model saving.'
        with self.assertRaisesMessage(ValueError, msg):
            c.save(force_insert=True, force_update=True)

        # Try to update something that doesn't have a primary key in the first
        # place.
        c1 = Counter(name="two", value=2)
        msg = 'Cannot force an update in save() with no primary key.'
        with self.assertRaisesMessage(ValueError, msg):
            with transaction.atomic():
                c1.save(force_update=True)
        c1.save(force_insert=True)

        # Won't work because we can't insert a pk of the same value.
        c.value = 5
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                c.save(force_insert=True)

        # Trying to update should still fail, even with manual primary keys, if
        # the data isn't in the database already.
        obj = WithCustomPK(name=1, value=1)
        msg = 'Forced update did not affect any rows.'
        with self.assertRaisesMessage(DatabaseError, msg):
            with transaction.atomic():
                obj.save(force_update=True)


class InheritanceTests(TestCase):
    def test_force_update_on_inherited_model(self):
        a = InheritedCounter(name="count", value=1, tag="spam")
        a.save()
        a.save(force_update=True)

    def test_force_update_on_proxy_model(self):
        a = ProxyCounter(name="count", value=1)
        a.save()
        a.save(force_update=True)

    def test_force_update_on_inherited_model_without_fields(self):
        '''
        Issue 13864: force_update fails on subclassed models, if they don't
        specify custom fields.
        '''
        a = SubCounter(name="count", value=1)
        a.save()
        a.value = 2
        a.save(force_update=True)

    def test_reset_pk_on_child_model(self):
        """
        Resetting the primary key to None on a child model should create a new
        object on save(), not overwrite the existing one.
        """
        # Create the first object
        derived = Derived.objects.create(f=True)
        original_pk = derived.pk

        # Get it through the parent model
        item = Item.objects.get(pk=derived.pk)
        obj1 = item.derived

        # Reset the PK and field
        obj1.reset()

        # Save should create a new object
        obj1.save()

        # Check that original object is still in database with f=True
        original_obj = Item.objects.get(pk=original_pk)
        self.assertTrue(original_obj.f)

        # Check that a new object was created with f=False
        self.assertNotEqual(obj1.pk, original_pk)
        self.assertFalse(obj1.f)

        # Should have 2 objects in database
        self.assertEqual(Derived.objects.count(), 2)

    def test_reset_pk_by_setting_child_pk_to_none(self):
        """
        Setting the child's pk (which is the parent link) to None should also
        create a new object.
        """
        # Create the first object
        derived = Derived.objects.create(f=True)
        original_pk = derived.pk

        # Reset the child's PK directly
        derived.pk = None
        derived.f = False

        # Save should create a new object
        derived.save()

        # Check that original object is still in database with f=True
        original_obj = Item.objects.get(pk=original_pk)
        self.assertTrue(original_obj.f)

        # Check that a new object was created with f=False
        self.assertNotEqual(derived.pk, original_pk)
        self.assertFalse(derived.f)

        # Should have 2 objects in database
        self.assertEqual(Derived.objects.count(), 2)
