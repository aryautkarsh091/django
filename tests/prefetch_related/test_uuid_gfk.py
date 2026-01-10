"""
Test for prefetch_related with GenericForeignKey pointing to models with UUID primary keys.
"""
from django.test import TestCase

from .models import Comment, Pet, TaggedItem


class UUIDGFKPrefetchTests(TestCase):
    """
    Tests for prefetch_related with GenericForeignKey when the related model
    uses a UUID field as its primary key.

    Regression test for the issue where prefetch_related returns None for
    GenericForeignKey fields when the target model uses a UUID primary key.
    """

    def test_prefetch_related_uuid_pk_with_charfield_object_id(self):
        """
        Test that prefetch_related works when GenericForeignKey (with CharField
        object_id) points to a model with UUID primary key.
        """
        # Pet model has UUID primary key
        pet1 = Pet.objects.create(name='Fluffy')
        pet2 = Pet.objects.create(name='Spot')

        # Comment model has CharField for object_pk and GFK to content_object
        comment1 = Comment.objects.create(
            comment='Nice pet!',
            content_object=pet1
        )
        comment2 = Comment.objects.create(
            comment='Cute!',
            content_object=pet2
        )

        # Test prefetch_related - should return 2 queries (comments + pets)
        with self.assertNumQueries(2):
            comments = list(Comment.objects.all().prefetch_related('content_object'))

        # Verify that content_object is correctly prefetched and not None
        with self.assertNumQueries(0):
            self.assertEqual(len(comments), 2)
            for comment in comments:
                self.assertIsNotNone(comment.content_object,
                    f"content_object should not be None for comment: {comment.comment}")
                self.assertIsInstance(comment.content_object, Pet)
                self.assertIn(comment.content_object.name, ['Fluffy', 'Spot'])

    def test_prefetch_related_uuid_pk_with_positiveintfield_object_id(self):
        """
        Test that prefetch_related still works correctly with non-UUID PKs.
        This is a sanity check to ensure we didn't break existing functionality.
        """
        # This test uses TaggedItem which has PositiveIntegerField for object_id
        from .models import Bookmark

        bookmark = Bookmark.objects.create(url='http://example.com/')
        tag1 = TaggedItem.objects.create(content_object=bookmark, tag='django')
        tag2 = TaggedItem.objects.create(content_object=bookmark, tag='python')

        # Prefetch should work normally
        with self.assertNumQueries(2):
            tags = list(TaggedItem.objects.all().prefetch_related('content_object'))

        with self.assertNumQueries(0):
            for tag in tags:
                self.assertIsNotNone(tag.content_object)
                self.assertEqual(tag.content_object.pk, bookmark.pk)

    def test_prefetch_related_multiple_uuid_objects(self):
        """
        Test prefetch_related with multiple UUID objects to ensure proper
        matching and no cross-contamination.
        """
        # Create multiple pets with UUID PKs
        pet1 = Pet.objects.create(name='Cat')
        pet2 = Pet.objects.create(name='Dog')
        pet3 = Pet.objects.create(name='Bird')

        # Create comments pointing to different pets
        comment1 = Comment.objects.create(comment='Loves fish', content_object=pet1)
        comment2 = Comment.objects.create(comment='Loves bones', content_object=pet2)
        comment3 = Comment.objects.create(comment='Loves seeds', content_object=pet3)
        comment4 = Comment.objects.create(comment='Also loves fish', content_object=pet1)

        # Prefetch all comments
        with self.assertNumQueries(2):
            comments = list(Comment.objects.all().order_by('id').prefetch_related('content_object'))

        # Verify each comment is correctly matched to its pet
        with self.assertNumQueries(0):
            self.assertEqual(comments[0].content_object.pk, pet1.pk)
            self.assertEqual(comments[0].content_object.name, 'Cat')
            self.assertEqual(comments[1].content_object.pk, pet2.pk)
            self.assertEqual(comments[1].content_object.name, 'Dog')
            self.assertEqual(comments[2].content_object.pk, pet3.pk)
            self.assertEqual(comments[2].content_object.name, 'Bird')
            self.assertEqual(comments[3].content_object.pk, pet1.pk)
            self.assertEqual(comments[3].content_object.name, 'Cat')

    def test_gfk_access_without_prefetch_uuid_pk(self):
        """
        Test that normal GFK access (without prefetch_related) works with UUID PKs.
        This validates that the __get__ method already handles UUID correctly.
        """
        pet = Pet.objects.create(name='Hamster')
        comment = Comment.objects.create(comment='So cute!', content_object=pet)

        # Access content_object without prefetch
        fetched_comment = Comment.objects.get(pk=comment.pk)
        self.assertIsNotNone(fetched_comment.content_object)
        self.assertEqual(fetched_comment.content_object.pk, pet.pk)
        self.assertEqual(fetched_comment.content_object.name, 'Hamster')
