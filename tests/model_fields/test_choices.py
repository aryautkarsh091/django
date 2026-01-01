from django.test import TestCase
from .models import TextChoiceModel, IntegerChoiceModel


class EnumFieldTypeTest(TestCase):
    """Test that TextChoices/IntegerChoices fields return proper types."""

    def test_text_choice_created_returns_str(self):
        """
        Test that a freshly created instance with TextChoices returns a str,
        not the enum member.
        """
        obj = TextChoiceModel(text_choice=TextChoiceModel.MyTextChoices.FIRST_CHOICE)
        # The value should be a str, not an enum member
        self.assertIsInstance(obj.text_choice, str)
        # The __str__ should return the value, not the enum representation
        self.assertEqual(str(obj.text_choice), "first")
        # The type should be exactly str, not a subclass
        self.assertEqual(type(obj.text_choice).__name__, 'str')

    def test_text_choice_saved_returns_str(self):
        """
        Test that a saved instance with TextChoices returns a str.
        """
        obj = TextChoiceModel.objects.create(
            text_choice=TextChoiceModel.MyTextChoices.FIRST_CHOICE
        )
        obj.refresh_from_db()
        self.assertIsInstance(obj.text_choice, str)
        self.assertEqual(str(obj.text_choice), "first")
        self.assertEqual(type(obj.text_choice).__name__, 'str')

    def test_text_choice_retrieved_returns_str(self):
        """
        Test that a retrieved instance with TextChoices returns a str.
        """
        TextChoiceModel.objects.create(
            text_choice=TextChoiceModel.MyTextChoices.FIRST_CHOICE
        )
        obj = TextChoiceModel.objects.last()
        self.assertIsInstance(obj.text_choice, str)
        self.assertEqual(str(obj.text_choice), "first")
        self.assertEqual(type(obj.text_choice).__name__, 'str')

    def test_integer_choice_created_returns_int(self):
        """
        Test that a freshly created instance with IntegerChoices returns an int,
        not the enum member.
        """
        obj = IntegerChoiceModel(int_choice=IntegerChoiceModel.MyIntegerChoices.FIRST)
        # Since IntegerChoices inherits from int, isinstance will pass
        # but we want to ensure it's the base int, not the enum
        self.assertIsInstance(obj.int_choice, int)
        self.assertEqual(type(obj.int_choice).__name__, 'int')

    def test_integer_choice_saved_returns_int(self):
        """
        Test that a saved instance with IntegerChoices returns an int.
        """
        obj = IntegerChoiceModel.objects.create(
            int_choice=IntegerChoiceModel.MyIntegerChoices.FIRST
        )
        obj.refresh_from_db()
        self.assertIsInstance(obj.int_choice, int)
        self.assertEqual(type(obj.int_choice).__name__, 'int')

    def test_integer_choice_retrieved_returns_int(self):
        """
        Test that a retrieved instance with IntegerChoices returns an int.
        """
        IntegerChoiceModel.objects.create(
            int_choice=IntegerChoiceModel.MyIntegerChoices.FIRST
        )
        obj = IntegerChoiceModel.objects.last()
        self.assertIsInstance(obj.int_choice, int)
        self.assertEqual(type(obj.int_choice).__name__, 'int')

    def test_text_choice_consistency(self):
        """
        Test that created and retrieved instances return the same type.
        """
        created_obj = TextChoiceModel.objects.create(
            text_choice=TextChoiceModel.MyTextChoices.FIRST_CHOICE
        )
        retrieved_obj = TextChoiceModel.objects.get(pk=created_obj.pk)
        
        # Both should be str with the same string representation
        self.assertEqual(type(created_obj.text_choice), type(retrieved_obj.text_choice))
        self.assertEqual(str(created_obj.text_choice), str(retrieved_obj.text_choice))
        self.assertEqual(str(created_obj.text_choice), "first")

    def test_integer_choice_consistency(self):
        """
        Test that created and retrieved instances return the same type.
        """
        created_obj = IntegerChoiceModel.objects.create(
            int_choice=IntegerChoiceModel.MyIntegerChoices.FIRST
        )
        retrieved_obj = IntegerChoiceModel.objects.get(pk=created_obj.pk)
        
        # Both should be int
        self.assertEqual(type(created_obj.int_choice), type(retrieved_obj.int_choice))
        self.assertEqual(type(created_obj.int_choice).__name__, 'int')
        self.assertEqual(type(retrieved_obj.int_choice).__name__, 'int')
