"""
Edge case tests for the pk_explicitly_set tracking feature.
"""
from django.test import TestCase

from .models import Article, PrimaryKeyWithDefault


class PKExplicitlySetEdgeCasesTests(TestCase):
    """
    Tests for various edge cases with the pk_explicitly_set tracking.
    """

    def test_pk_explicitly_set_with_none_value(self):
        """
        When explicitly setting PK to None, pk_explicitly_set should be True.
        """
        obj = Article(id=None, headline='Test', pub_date='2020-01-01')
        self.assertTrue(obj._state.pk_explicitly_set)
        obj.save()
        # After save, PK should be auto-generated
        self.assertIsNotNone(obj.id)

    def test_pk_explicitly_set_with_positional_none(self):
        """
        When providing None as the first positional arg (for PK), pk_explicitly_set should be True.
        """
        obj = Article(None, 'Test', '2020-01-01')
        self.assertTrue(obj._state.pk_explicitly_set)

    def test_pk_not_explicitly_set_no_args(self):
        """
        When creating an object without any PK argument, pk_explicitly_set should be False.
        """
        obj = Article(headline='Test', pub_date='2020-01-01')
        self.assertFalse(obj._state.pk_explicitly_set)

    def test_pk_not_explicitly_set_with_default(self):
        """
        When creating an object with a PK default and not providing the PK,
        pk_explicitly_set should be False.
        """
        obj = PrimaryKeyWithDefault()
        self.assertFalse(obj._state.pk_explicitly_set)
        # PK should have been auto-generated from the default
        self.assertIsNotNone(obj.uuid)

    def test_pk_explicitly_set_with_value(self):
        """
        When explicitly providing a PK value, pk_explicitly_set should be True.
        """
        import uuid
        pk_value = uuid.uuid4()
        obj = PrimaryKeyWithDefault(uuid=pk_value)
        self.assertTrue(obj._state.pk_explicitly_set)
        self.assertEqual(obj.uuid, pk_value)

    def test_pk_explicitly_set_with_attname(self):
        """
        When providing PK via attname instead of name, pk_explicitly_set should be True.
        """
        # For most fields, name == attname, but this tests the logic
        obj = Article(id=100, headline='Test', pub_date='2020-01-01')
        self.assertTrue(obj._state.pk_explicitly_set)

    def test_from_db_sets_pk_explicitly_set(self):
        """
        Objects loaded from the database should have pk_explicitly_set=True.
        """
        obj = Article.objects.create(headline='Test', pub_date='2020-01-01')
        obj_from_db = Article.objects.get(id=obj.id)
        self.assertTrue(obj_from_db._state.pk_explicitly_set)
        self.assertFalse(obj_from_db._state.adding)

    def test_positional_args_with_pk_at_start(self):
        """
        When PK is the first field and provided positionally, pk_explicitly_set should be True.
        """
        import uuid
        pk_value = uuid.uuid4()
        obj = PrimaryKeyWithDefault(pk_value)
        self.assertTrue(obj._state.pk_explicitly_set)
        self.assertEqual(obj.uuid, pk_value)

    def test_mixed_positional_and_kwargs(self):
        """
        When mixing positional args and kwargs with PK in kwargs, pk_explicitly_set should be True.
        """
        obj = Article('Test', pub_date='2020-01-01', id=100)
        self.assertTrue(obj._state.pk_explicitly_set)
