"""
Test case for bug: Resetting primary key for a child model doesn't work.
"""
from django.test import TestCase
from django.db import models


class PKResetTests(TestCase):
    """
    Test that setting pk to None works correctly for child models
    in multi-table inheritance.
    """

    def test_reset_pk_on_child_model_creates_new_object(self):
        """
        Setting pk to None on a child model instance should result in
        a new object being created when save() is called, not overwriting
        the existing object.
        """
        from .models import Restaurant, Place

        # Create a restaurant
        restaurant = Restaurant.objects.create(
            name="Test Restaurant",
            address="123 Test St",
            serves_hot_dogs=True,
            serves_pizza=False,
            rating=5
        )
        original_pk = restaurant.pk
        original_place_pk = restaurant.place_ptr_id

        # Get through parent and back to child
        place = Place.objects.get(pk=original_pk)
        obj = place.restaurant

        # Reset the pk
        obj.pk = None
        obj.name = "New Restaurant"

        # Save should create a new object
        obj.save()

        # Should have a different pk
        self.assertIsNotNone(obj.pk)
        self.assertNotEqual(obj.pk, original_pk)

        # Original object should still exist
        original_restaurant = Restaurant.objects.get(pk=original_pk)
        self.assertEqual(original_restaurant.name, "Test Restaurant")
        self.assertTrue(original_restaurant.serves_hot_dogs)

        # New object should exist
        new_restaurant = Restaurant.objects.get(pk=obj.pk)
        self.assertEqual(new_restaurant.name, "New Restaurant")
        self.assertTrue(new_restaurant.serves_hot_dogs)

        # Should have 2 restaurants
        self.assertEqual(Restaurant.objects.count(), 2)

    def test_reset_pk_on_grandchild_model(self):
        """
        Test that resetting pk works for models with multiple levels
        of inheritance.
        """
        from .models import ItalianRestaurant, Restaurant, Place

        # Create an italian restaurant
        italian = ItalianRestaurant.objects.create(
            name="Test Italian",
            address="456 Test Ave",
            serves_hot_dogs=False,
            serves_pizza=True,
            serves_gnocchi=True,
            rating=4
        )
        original_pk = italian.pk

        # Get through parent and back to child
        place = Place.objects.get(pk=original_pk)
        obj = place.restaurant.italianrestaurant

        # Reset the pk
        obj.pk = None
        obj.name = "New Italian"

        # Save should create a new object
        obj.save()

        # Should have a different pk
        self.assertIsNotNone(obj.pk)
        self.assertNotEqual(obj.pk, original_pk)

        # Original should still exist
        original = ItalianRestaurant.objects.get(pk=original_pk)
        self.assertEqual(original.name, "Test Italian")

        # New object should exist
        new_italian = ItalianRestaurant.objects.get(pk=obj.pk)
        self.assertEqual(new_italian.name, "New Italian")

        # Should have 2 italian restaurants
        self.assertEqual(ItalianRestaurant.objects.count(), 2)
