"""
Test that enum serialization works correctly with translated values.
"""
import enum

from django.db import models
from django.db.migrations.writer import MigrationWriter
from django.test import SimpleTestCase
from django.utils.translation import gettext_lazy as _


class EnumTranslationSerializationTests(SimpleTestCase):
    """
    Test that enum serialization uses the name instead of value,
    which prevents issues when values are translated.
    """

    def test_enum_with_translated_values_serialization(self):
        """
        Test that enums with translated values are serialized using their name,
        not their value, to prevent issues when translations change.
        """
        class Status(enum.Enum):
            GOOD = _('Good')
            BAD = _('Bad')

        # Serialize the enum
        string, imports = MigrationWriter.serialize(Status.GOOD)

        # The serialization should use the name 'GOOD', not the value
        self.assertIn("['GOOD']", string)
        self.assertNotIn("(_('Good'))", string)
        self.assertNotIn("('Good')", string)

        # Verify the module is imported correctly
        self.assertIn('import migrations.test_enum_translation', imports)

    def test_enum_with_string_values_serialization(self):
        """
        Test that enums with plain string values use name-based serialization.
        """
        class TextStatus(enum.Enum):
            ACTIVE = 'active'
            INACTIVE = 'inactive'

        string, imports = MigrationWriter.serialize(TextStatus.ACTIVE)

        # Should use name, not value
        self.assertIn("['ACTIVE']", string)
        self.assertNotIn("('active')", string)

    def test_enum_with_int_values_serialization(self):
        """
        Test that IntEnums also use name-based serialization.
        """
        class Priority(enum.IntEnum):
            HIGH = 1
            MEDIUM = 2
            LOW = 3

        string, imports = MigrationWriter.serialize(Priority.HIGH)

        # Should use name, not value
        self.assertIn("['HIGH']", string)
        self.assertNotIn("(1)", string)

    def test_field_with_enum_default_serialization(self):
        """
        Test that CharField with enum default serializes correctly.
        """
        class Status(enum.Enum):
            GOOD = _('Good')
            BAD = _('Bad')

        field = models.CharField(default=Status.GOOD, max_length=128)
        string, imports = MigrationWriter.serialize(field)

        # The field serialization should use name-based enum access
        self.assertIn("['GOOD']", string)
        self.assertNotIn("(_('Good'))", string)

    def test_enum_in_choices_serialization(self):
        """
        Test that enums used in choices are serialized correctly.
        """
        class Status(enum.Enum):
            GOOD = 'good'
            BAD = 'bad'

        field = models.CharField(
            default=Status.GOOD,
            choices=[(m.value, m) for m in Status],
            max_length=128
        )
        string, imports = MigrationWriter.serialize(field)

        # Both the default and choices should use name-based serialization
        self.assertIn("['GOOD']", string)
        self.assertIn("['BAD']", string)
        # Values in the choices tuple should still be strings
        self.assertIn("'good'", string)
        self.assertIn("'bad'", string)
