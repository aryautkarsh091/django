"""
Test for forms.DecimalField with dict values.
"""
from django.core.exceptions import ValidationError
from django.forms import DecimalField
from django.test import SimpleTestCase


class DecimalFieldDictTest(SimpleTestCase):

    def test_decimalfield_with_dict(self):
        """
        forms.DecimalField should raise ValidationError (not TypeError)
        when passed a dict.
        """
        f = DecimalField(max_digits=4, decimal_places=2)
        with self.assertRaisesMessage(ValidationError, "'Enter a number.'"):
            f.clean({'key': 'value'})
