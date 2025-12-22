"""
Test for resetting primary key in child models.
"""
from django.test import TestCase

from .models import Place, Restaurant


class PrimaryKeyResetTests(TestCase):
    def test_reset_parent_pk_in_child_model(self):
        """
        Test that setting the parent's primary key to None on a child model
        instance creates a new object on save(), not an update.
        """
        # Create a restaurant
        restaurant = Restaurant.objects.create(
            name="Original",
            address="123 Main St",
            serves_hot_dogs=True,
            serves_pizza=True,
            rating=5
        )
        original_restaurant_pk = restaurant.pk
        original_place_pk = restaurant.place_ptr_id

        # Verify it was created
        self.assertEqual(Restaurant.objects.count(), 1)
        self.assertEqual(Place.objects.count(), 1)

        # Reset the parent's PK (both the direct PK and the ptr field)
        restaurant.pk = None
        restaurant.place_ptr_id = None
        restaurant.name = "New Restaurant"

        # Save should create a new object
        restaurant.save()

        # Now we should have 2 restaurants and 2 places
        self.assertEqual(Restaurant.objects.count(), 2)
        self.assertEqual(Place.objects.count(), 2)

        # The new restaurant should have a different PK
        self.assertNotEqual(restaurant.pk, original_restaurant_pk)
        self.assertNotEqual(restaurant.place_ptr_id, original_place_pk)

        # The original restaurant should still exist
        original = Restaurant.objects.get(pk=original_restaurant_pk)
        self.assertEqual(original.name, "Original")

        # The new restaurant should have the new name
        new_restaurant = Restaurant.objects.get(pk=restaurant.pk)
        self.assertEqual(new_restaurant.name, "New Restaurant")

    def test_reset_method_on_child_model(self):
        """
        Test the scenario from the bug report where a reset() method
        sets the PK to None and the object should be created as new.
        """
        # Create initial restaurant
        restaurant = Restaurant.objects.create(
            name="Test Restaurant",
            address="456 Oak Ave",
            serves_hot_dogs=False,
            serves_pizza=True,
            rating=3
        )
        original_pk = restaurant.pk

        # Get the object through parent and downcast to child
        place = Place.objects.get(pk=original_pk)
        restaurant_obj = place.restaurant

        # Reset the object (simulating the bug scenario)
        restaurant_obj.pk = None
        restaurant_obj.name = "Reset Restaurant"
        restaurant_obj.rating = 4

        # Save should create a new object, not update the existing one
        restaurant_obj.save()

        # Should now have 2 restaurants
        self.assertEqual(Restaurant.objects.count(), 2)
        self.assertEqual(Place.objects.count(), 2)

        # The original should still exist with original values
        original = Restaurant.objects.get(pk=original_pk)
        self.assertEqual(original.name, "Test Restaurant")
        self.assertEqual(original.rating, 3)

        # The new object should have new values
        new_obj = Restaurant.objects.get(pk=restaurant_obj.pk)
        self.assertEqual(new_obj.name, "Reset Restaurant")
        self.assertEqual(new_obj.rating, 4)
        self.assertNotEqual(new_obj.pk, original_pk)
