"""
Test case for admin.E108 raised on fields accessible only via instance.
This tests the fix for the bug where fields with descriptors that raise
exceptions when accessed on the model class (rather than on instances)
were incorrectly flagged with admin.E108.
"""
from django.contrib.admin.options import ModelAdmin
from django.contrib.admin.sites import AdminSite
from django.core.checks import Error
from django.db import models
from django.test import SimpleTestCase


class DescriptorFieldDescriptor:
    """
    A descriptor that mimics the behavior of django-positions PositionField.
    When accessed on the model class (not an instance), the descriptor
    raises an exception, causing hasattr(model, field_name) to return False.
    """

    def __init__(self, field):
        self.field = field

    def __get__(self, instance, owner):
        if instance is None:
            # This simulates the behavior that causes hasattr to return False
            raise AttributeError("DescriptorField is only accessible via instances")
        return instance.__dict__.get(self.field.name, self.field.default)

    def __set__(self, instance, value):
        instance.__dict__[self.field.name] = value


class DescriptorField(models.IntegerField):
    """
    A field that mimics the behavior of django-positions PositionField.
    When accessed on the model class (not an instance), the descriptor
    raises an exception, causing hasattr(model, field_name) to return False.
    However, the field should still be accessible via model._meta.get_field().
    """

    def contribute_to_class(self, cls, name, private_only=False):
        super().contribute_to_class(cls, name, private_only=private_only)
        # Replace the field descriptor with our custom one that raises on class access
        setattr(cls, name, DescriptorFieldDescriptor(self))


class TestModel(models.Model):
    """Test model with a descriptor field that raises on class access."""
    name = models.CharField(max_length=100)
    position = DescriptorField(default=0)

    class Meta:
        app_label = 'modeladmin'


class ListDisplayDescriptorTests(SimpleTestCase):
    """
    Tests for _check_list_display_item with fields that are only
    accessible via instance (not via class attribute access).
    """

    def test_descriptor_field_should_not_raise_E108(self):
        """
        A field that raises AttributeError when accessed on the model class
        but exists in model._meta should not raise admin.E108.
        """
        class TestModelAdmin(ModelAdmin):
            list_display = ['name', 'position']

        admin_obj = TestModelAdmin(TestModel, AdminSite())
        errors = admin_obj.check()

        # Should not have any errors
        self.assertEqual(errors, [])

    def test_truly_missing_field_still_raises_E108(self):
        """
        Fields that don't exist at all should still raise admin.E108.
        """
        class TestModelAdmin(ModelAdmin):
            list_display = ['name', 'non_existent_field']

        admin_obj = TestModelAdmin(TestModel, AdminSite())
        errors = admin_obj.check()

        # Should have E108 error for non_existent_field
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0].id, 'admin.E108')
        self.assertIn('non_existent_field', errors[0].msg)

    def test_descriptor_m2m_field_should_raise_E109(self):
        """
        Test that ManyToManyField with descriptor behavior still raises E109.
        This tests the case from the bug report where hasattr returns False
        but get_field returns a ManyToManyField.
        """

        class M2MDescriptor:
            """Custom descriptor that raises on class access."""

            def __init__(self, field):
                self.field = field

            def __get__(self, instance, owner):
                if instance is None:
                    raise AttributeError("Only accessible via instance")
                return self.field.__get__(instance, owner)

        class TestModelWithM2M(models.Model):
            name = models.CharField(max_length=100)
            users = models.ManyToManyField('auth.User')

            class Meta:
                app_label = 'modeladmin'

        # Store the original descriptor
        original_descriptor = TestModelWithM2M.users

        # Replace with our descriptor that raises on class access
        TestModelWithM2M.users = M2MDescriptor(original_descriptor)

        try:
            class TestModelAdmin(ModelAdmin):
                list_display = ['name', 'users']

            admin_obj = TestModelAdmin(TestModelWithM2M, AdminSite())
            errors = admin_obj.check()

            # Should have E109 error for ManyToManyField
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0].id, 'admin.E109')
            self.assertIn('ManyToManyField', errors[0].msg)
        finally:
            # Restore original descriptor
            TestModelWithM2M.users = original_descriptor

    def test_model_method_still_works(self):
        """
        Test that model methods that return None still work correctly.
        This tests the case from ticket #28490.
        """

        class TestModelWithMethod(models.Model):
            name = models.CharField(max_length=100)

            def get_status(self):
                return None

            class Meta:
                app_label = 'modeladmin'

        class TestModelAdmin(ModelAdmin):
            list_display = ['name', 'get_status']

        admin_obj = TestModelAdmin(TestModelWithMethod, AdminSite())
        errors = admin_obj.check()

        # Should not have any errors
        self.assertEqual(errors, [])

    def test_descriptor_and_field_both_present(self):
        """
        Test when a descriptor exists on the class but also a field
        exists via get_field. This is the core bug scenario.
        """
        # Use the TestModel which has both name and position fields
        # where position has a descriptor that raises on class access
        class TestModelAdmin(ModelAdmin):
            list_display = ['name', 'position']

        admin_obj = TestModelAdmin(TestModel, AdminSite())
        errors = admin_obj.check()

        # Should not have any errors - position is accessible via get_field
        self.assertEqual(errors, [])

    def test_callable_item_in_list_display(self):
        """
        Test that callable items in list_display still work.
        """

        def custom_display(obj):
            return "custom"

        class TestModelAdmin(ModelAdmin):
            list_display = ['name', custom_display]

        admin_obj = TestModelAdmin(TestModel, AdminSite())
        errors = admin_obj.check()

        # Should not have any errors
        self.assertEqual(errors, [])

    def test_admin_method_in_list_display(self):
        """
        Test that ModelAdmin methods in list_display still work.
        """

        class TestModelAdmin(ModelAdmin):
            list_display = ['name', 'custom_method']

            def custom_method(self, obj):
                return "custom"

        admin_obj = TestModelAdmin(TestModel, AdminSite())
        errors = admin_obj.check()

        # Should not have any errors
        self.assertEqual(errors, [])
