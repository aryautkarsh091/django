"""
Tests for widget override in formfield_for_foreignkey and formfield_for_manytomany.

This tests the fix for allowing widget parameter override in formfield_for_manytomany(),
making it consistent with formfield_for_foreignkey() behavior.
"""
from django import forms
from django.contrib import admin
from django.contrib.admin import widgets
from django.test import SimpleTestCase

from .models import Band, School


class WidgetOverrideTests(SimpleTestCase):
    """
    Tests to ensure that widget parameter can be overridden in both
    formfield_for_foreignkey() and formfield_for_manytomany().
    """

    def test_formfield_for_foreignkey_widget_override(self):
        """
        Test that widget parameter in formfield_for_foreignkey() can be overridden.
        This should work correctly.
        """
        class CustomWidget(forms.Select):
            pass

        class EventAdmin(admin.ModelAdmin):
            def formfield_for_foreignkey(self, db_field, request, **kwargs):
                if db_field.name == 'main_band':
                    kwargs['widget'] = CustomWidget
                return super().formfield_for_foreignkey(db_field, request, **kwargs)

        from .models import Event
        ma = EventAdmin(Event, admin.site)
        ff = ma.formfield_for_dbfield(Event._meta.get_field('main_band'), request=None)

        # Unwrap the widget wrapper if needed
        if hasattr(ff, 'widget') and hasattr(ff.widget, 'widget'):
            widget = ff.widget.widget
        else:
            widget = ff.widget if hasattr(ff, 'widget') else None

        self.assertIsInstance(widget, CustomWidget)

    def test_formfield_for_manytomany_with_filter_vertical_respects_widget_override(self):
        """
        Test that widget parameter in formfield_for_manytomany() can be overridden
        even when filter_vertical is set. This currently fails.
        """
        class CustomWidget(forms.SelectMultiple):
            pass

        class SchoolAdmin(admin.ModelAdmin):
            filter_vertical = ('students',)

            def formfield_for_manytomany(self, db_field, request, **kwargs):
                if db_field.name == 'students':
                    kwargs['widget'] = CustomWidget
                return super().formfield_for_manytomany(db_field, request, **kwargs)

        ma = SchoolAdmin(School, admin.site)
        ff = ma.formfield_for_dbfield(School._meta.get_field('students'), request=None)

        # Unwrap the widget wrapper if needed
        if hasattr(ff, 'widget') and hasattr(ff.widget, 'widget'):
            widget = ff.widget.widget
        else:
            widget = ff.widget if hasattr(ff, 'widget') else None

        # This should be CustomWidget, not FilteredSelectMultiple
        self.assertIsInstance(widget, CustomWidget)

    def test_formfield_for_manytomany_widget_override(self):
        """
        Test that widget parameter in formfield_for_manytomany() can be overridden.
        This currently fails but should work after the fix.
        """
        class CustomWidget(forms.SelectMultiple):
            pass

        class BandAdmin(admin.ModelAdmin):
            def formfield_for_manytomany(self, db_field, request, **kwargs):
                if db_field.name == 'members':
                    kwargs['widget'] = CustomWidget
                return super().formfield_for_manytomany(db_field, request, **kwargs)

        ma = BandAdmin(Band, admin.site)
        ff = ma.formfield_for_dbfield(Band._meta.get_field('members'), request=None)

        # Unwrap the widget wrapper if needed
        if hasattr(ff, 'widget') and hasattr(ff.widget, 'widget'):
            widget = ff.widget.widget
        else:
            widget = ff.widget if hasattr(ff, 'widget') else None

        self.assertIsInstance(widget, CustomWidget)

    def test_formfield_for_manytomany_widget_instance_override(self):
        """
        Test that widget instances can also be passed and respected.
        """
        custom_widget = forms.SelectMultiple(attrs={'class': 'custom-class'})

        class SchoolAdmin(admin.ModelAdmin):
            def formfield_for_manytomany(self, db_field, request, **kwargs):
                if db_field.name == 'students':
                    kwargs['widget'] = custom_widget
                return super().formfield_for_manytomany(db_field, request, **kwargs)

        ma = SchoolAdmin(School, admin.site)
        ff = ma.formfield_for_dbfield(School._meta.get_field('students'), request=None)

        # Unwrap the widget wrapper if needed
        if hasattr(ff, 'widget') and hasattr(ff.widget, 'widget'):
            widget = ff.widget.widget
        else:
            widget = ff.widget if hasattr(ff, 'widget') else None

        # Check it's the same instance or at least has the custom attribute
        self.assertIsInstance(widget, forms.SelectMultiple)
        self.assertIn('custom-class', widget.attrs.get('class', ''))

    def test_formfield_for_manytomany_with_raw_id_respects_widget_override(self):
        """
        Test that widget parameter can override raw_id_fields setting.
        """
        class CustomWidget(forms.SelectMultiple):
            pass

        class BandAdmin(admin.ModelAdmin):
            raw_id_fields = ('members',)

            def formfield_for_manytomany(self, db_field, request, **kwargs):
                if db_field.name == 'members':
                    kwargs['widget'] = CustomWidget
                return super().formfield_for_manytomany(db_field, request, **kwargs)

        ma = BandAdmin(Band, admin.site)
        ff = ma.formfield_for_dbfield(Band._meta.get_field('members'), request=None)

        # Unwrap the widget wrapper if needed
        if hasattr(ff, 'widget') and hasattr(ff.widget, 'widget'):
            widget = ff.widget.widget
        else:
            widget = ff.widget if hasattr(ff, 'widget') else None

        # This should be CustomWidget, not ManyToManyRawIdWidget
        self.assertIsInstance(widget, CustomWidget)

    def test_formfield_for_manytomany_without_override_uses_default(self):
        """
        Test that without widget override, filter_vertical still works.
        """
        class SchoolAdmin(admin.ModelAdmin):
            filter_vertical = ('students',)

        ma = SchoolAdmin(School, admin.site)
        ff = ma.formfield_for_dbfield(School._meta.get_field('students'), request=None)

        # Unwrap the widget wrapper if needed
        if hasattr(ff, 'widget') and hasattr(ff.widget, 'widget'):
            widget = ff.widget.widget
        else:
            widget = ff.widget if hasattr(ff, 'widget') else None

        # This should be FilteredSelectMultiple when not overridden
        self.assertIsInstance(widget, widgets.FilteredSelectMultiple)
