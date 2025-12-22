from django.db import DatabaseError, IntegrityError, transaction
from django.test import TestCase

from .models import (
    Counter, InheritedCounter, ProxyCounter, SubCounter, WithCustomPK,
    WithUUIDPKAndDefault,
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


class PKWithDefaultTests(TestCase):
    def test_save_with_explicit_pk_value_when_pk_has_default(self):
        """
        When a model instance with a pk field that has a default is saved
        with an explicit pk value, it should perform an UPDATE if the row
        exists, not force an INSERT.

        This tests the fix for the issue where Django 3.0+ would incorrectly
        force an INSERT when _state.adding=True and pk has a default, even
        when an explicit pk value was provided.
        """
        # Create initial object
        s0 = WithUUIDPKAndDefault.objects.create()
        original_pk = s0.pk

        # Create a new instance with explicit pk from existing object
        # This should UPDATE the existing row, not try to INSERT
        s1 = WithUUIDPKAndDefault(pk=s0.pk, name='Updated via explicit pk')
        s1.save()

        # Verify the object was updated, not inserted as a duplicate
        self.assertEqual(WithUUIDPKAndDefault.objects.count(), 1)
        self.assertEqual(WithUUIDPKAndDefault.objects.get(pk=original_pk).name, 'Updated via explicit pk')

    def test_save_without_explicit_pk_when_pk_has_default(self):
        """
        When a model instance with a pk field that has a default is saved
        without an explicit pk value, it should still force an INSERT
        (the optimization from ticket #29260).
        """
        # This should do a single INSERT, not UPDATE then INSERT
        with self.assertNumQueries(1):
            obj = WithUUIDPKAndDefault(name='New object')
            obj.save()

        # Verify object was created
        self.assertEqual(WithUUIDPKAndDefault.objects.filter(pk=obj.pk).count(), 1)

    def test_loaddata_like_scenario(self):
        """
        Test a scenario similar to loaddata where objects are loaded with
        explicit pk values and may already exist in the database.
        """
        # Create initial object (simulating first fixture load)
        s0 = WithUUIDPKAndDefault.objects.create(name='Original')
        original_pk = s0.pk

        # Simulate loading the same fixture again with explicit pk
        # (this is what loaddata does)
        s1 = WithUUIDPKAndDefault(pk=original_pk, name='Updated from fixture')
        s1.save()

        # Verify no duplicate was created
        self.assertEqual(WithUUIDPKAndDefault.objects.count(), 1)
        self.assertEqual(WithUUIDPKAndDefault.objects.get(pk=original_pk).name, 'Updated from fixture')

    def test_explicit_pk_with_id_kwarg(self):
        """
        Test that using id=value (field name) instead of pk=value works correctly.
        """
        # Create initial object
        s0 = WithUUIDPKAndDefault.objects.create(name='Original')
        original_pk = s0.pk

        # Create instance using id=value instead of pk=value
        s1 = WithUUIDPKAndDefault(id=original_pk, name='Updated via id')
        s1.save()

        # Verify the object was updated, not inserted
        self.assertEqual(WithUUIDPKAndDefault.objects.count(), 1)
        self.assertEqual(WithUUIDPKAndDefault.objects.get(pk=original_pk).name, 'Updated via id')

    def test_resave_instance_with_default_pk(self):
        """
        Test that resaving an existing instance doesn't force INSERT.
        """
        # Create and save an instance
        s0 = WithUUIDPKAndDefault.objects.create(name='Original')

        # Modify and resave
        s0.name = 'Modified'
        s0.save()

        # Verify no duplicate was created
        self.assertEqual(WithUUIDPKAndDefault.objects.count(), 1)
        self.assertEqual(WithUUIDPKAndDefault.objects.get(pk=s0.pk).name, 'Modified')
