"""
Test for DecimalField.to_python() with dict values.
"""
from django.core.exceptions import ValidationError
from django.db import models
from django.test import TestCase


class DecimalFieldDictTests(TestCase):

    def test_to_python_with_dict(self):
        """
        DecimalField.to_python() should raise ValidationError (not TypeError)
        when passed a dict.
        """
        f = models.DecimalField(max_digits=4, decimal_places=2)
        with self.assertRaises(ValidationError):
            f.to_python({'key': 'value'})
