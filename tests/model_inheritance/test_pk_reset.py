"""
Test for resetting primary key on child models with multi-table inheritance.
"""
from django.test import TestCase

from .models import Place, Restaurant


class PrimaryKeyResetTest(TestCase):
    """Test that resetting the primary key works for child models."""

    def test_reset_parent_pk(self):
        """Resetting the PK on a parent model should create a new object."""
        place1 = Place.objects.create(name="Original Place", address="123 Main St")
        original_pk = place1.pk

        # Reset the PK and save - should create a new object
        place1.pk = None
        place1.name = "New Place"
        place1.save()

        # Should have created a new object with a different PK
        self.assertIsNotNone(place1.pk)
        self.assertNotEqual(place1.pk, original_pk)

        # Both objects should exist
        self.assertEqual(Place.objects.count(), 2)
        self.assertTrue(Place.objects.filter(pk=original_pk).exists())
        self.assertTrue(Place.objects.filter(pk=place1.pk).exists())

    def test_reset_child_pk(self):
        """Resetting the PK on a child model should create a new object."""
        restaurant1 = Restaurant.objects.create(
            name="Original Restaurant",
            address="123 Main St",
            serves_hot_dogs=True,
            serves_pizza=False
        )
        original_pk = restaurant1.pk

        # Reset the PK and save - should create a new object
        restaurant1.pk = None
        restaurant1.name = "New Restaurant"
        restaurant1.save()

        # Should have created a new object with a different PK
        self.assertIsNotNone(restaurant1.pk)
        self.assertNotEqual(restaurant1.pk, original_pk)

        # Both objects should exist
        self.assertEqual(Restaurant.objects.count(), 2)
        self.assertTrue(Restaurant.objects.filter(pk=original_pk).exists())
        self.assertTrue(Restaurant.objects.filter(pk=restaurant1.pk).exists())

        # Both Place objects should also exist
        self.assertEqual(Place.objects.count(), 2)

    def test_reset_child_pk_via_parent_field(self):
        """
        Resetting the PK on a child model by accessing parent field
        should create a new object.
        """
        restaurant1 = Restaurant.objects.create(
            name="Original Restaurant",
            address="123 Main St",
            serves_hot_dogs=True,
            serves_pizza=False
        )
        original_pk = restaurant1.pk

        # Get the child object through parent and reset PK
        place = Place.objects.get(pk=restaurant1.pk)
        obj = place.restaurant
        obj.pk = None
        obj.name = "New Restaurant"
        obj.save()

        # Should have created a new object with a different PK
        self.assertIsNotNone(obj.pk)
        self.assertNotEqual(obj.pk, original_pk)

        # Both objects should exist
        self.assertEqual(Restaurant.objects.count(), 2)
        self.assertEqual(Place.objects.count(), 2)
