"""
Tests for ForeignKey.validate() using the base manager instead of the default manager.
"""
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import (
    Article, FavoriteArticle, Item, ItemReference,
    PersonWithActiveManager, Profile,
)


class ForeignKeyValidationWithManagersTestCase(TestCase):
    """
    Test that ForeignKey.validate() uses _base_manager instead of _default_manager.
    This ensures that validation doesn't fail when forms or other code explicitly
    use a different queryset that includes objects excluded by the default manager.
    """

    def test_foreignkey_validate_with_filtered_default_manager(self):
        """
        Test that ForeignKey validation works with objects excluded by default manager.
        """
        # Create an archived article
        archived_article = Article.objects.create(title='Archived Article', archived=True)

        # Create an active article
        active_article = Article.objects.create(title='Active Article', archived=False)

        # Verify the default manager filters out the archived article
        self.assertEqual(Article.objects.count(), 1)
        self.assertIn(active_article, Article.objects.all())
        self.assertNotIn(archived_article, Article.objects.all())

        # Verify the base manager includes both articles
        self.assertEqual(Article._base_manager.count(), 2)

        # Get the ForeignKey field
        fk_field = FavoriteArticle._meta.get_field('article')

        # Create a FavoriteArticle instance
        favorite = FavoriteArticle()

        # Validation should succeed for the active article (in default manager)
        try:
            fk_field.validate(active_article.pk, favorite)
        except ValidationError:
            self.fail("Validation failed for active article")

        # Validation should succeed for the archived article (not in default manager,
        # but in base manager) - this is the key fix
        try:
            fk_field.validate(archived_article.pk, favorite)
        except ValidationError:
            self.fail("Validation failed for archived article. "
                     "ForeignKey.validate() should use _base_manager, not _default_manager")

    def test_foreignkey_validate_with_limit_choices_to(self):
        """
        Test that limit_choices_to still works with base manager.
        """
        # Create items
        public_special = Item.objects.create(name='Public Special', is_public=True, is_special=True)
        private_special = Item.objects.create(name='Private Special', is_public=False, is_special=True)
        public_normal = Item.objects.create(name='Public Normal', is_public=True, is_special=False)

        # Get the ForeignKey field
        fk_field = ItemReference._meta.get_field('item')
        ref = ItemReference()

        # Validation should succeed for public special item (matches limit_choices_to)
        try:
            fk_field.validate(public_special.pk, ref)
        except ValidationError:
            self.fail("Validation failed for public special item")

        # Validation should succeed for private special item even though it's
        # excluded by default manager (because base manager includes it and it
        # matches limit_choices_to)
        try:
            fk_field.validate(private_special.pk, ref)
        except ValidationError:
            self.fail("Validation failed for private special item. "
                     "Should validate using _base_manager")

        # Validation should fail for public normal item (doesn't match limit_choices_to)
        with self.assertRaises(ValidationError):
            fk_field.validate(public_normal.pk, ref)

    def test_onetoonefield_validate_with_filtered_default_manager(self):
        """
        Test that OneToOneField validation also uses _base_manager.
        OneToOneField inherits from ForeignKey, so this should work automatically.
        """
        # Create an inactive person
        inactive_person = PersonWithActiveManager.objects.create(name='Inactive Person', active=False)

        # Create an active person
        active_person = PersonWithActiveManager.objects.create(name='Active Person', active=True)

        # Get the OneToOneField
        o2o_field = Profile._meta.get_field('person')
        profile = Profile()

        # Validation should succeed for active person
        try:
            o2o_field.validate(active_person.pk, profile)
        except ValidationError:
            self.fail("Validation failed for active person")

        # Validation should succeed for inactive person (using _base_manager)
        try:
            o2o_field.validate(inactive_person.pk, profile)
        except ValidationError:
            self.fail("Validation failed for inactive person. "
                     "OneToOneField.validate() should use _base_manager")

    def test_foreignkey_validate_with_nonexistent_value(self):
        """
        Test that validation still fails for truly nonexistent objects.
        """
        fk_field = FavoriteArticle._meta.get_field('article')
        favorite = FavoriteArticle()

        # Validation should fail for a nonexistent ID
        with self.assertRaises(ValidationError) as cm:
            fk_field.validate(99999, favorite)

        self.assertEqual(cm.exception.code, 'invalid')
