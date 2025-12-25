# RadioSelect Widget Blank Option Fix

## Issue Summary

When using a `RadioSelect` widget for a `ForeignKey` field with `blank=False` in a `ModelForm`, Django was incorrectly rendering a blank option ("-------") even though the field was required. This was confusing for users because radio buttons have an inherent unfilled state (no option selected), making the "-------" option look suspiciously like a valid choice.

## The Problem

### Before the Fix

```python
class TestRun(models.Model):
    data_file = models.ForeignKey(
        BatchData,
        on_delete=models.SET_NULL,
        null=True,
        blank=False  # Field is required in forms
    )

class TestRunForm(ModelForm):
    class Meta:
        model = TestRun
        fields = ['data_file']
        widgets = {'data_file': RadioSelect()}
```

This would render:
```html
<ul id="id_data_file">
 <li>
   <label for="id_data_file_0">
     <input checked="checked" id="id_data_file_0" name="data_file" type="radio" value="">
     ---------
   </label>
 </li>
 <li>
   <label for="id_data_file_1">
     <input id="id_data_file_1" name="data_file" type="radio" value="1">
     First Data File
   </label>
 </li>
</ul>
```

The blank option was rendered and even checked by default, which is unnecessary for radio buttons.

## The Solution

Modified `ModelChoiceField.__init__()` in `django/forms/models.py` to check if the widget is a `RadioSelect` or `CheckboxSelectMultiple`. These widgets have inherent empty states (no option selected), so they don't need a blank option when the field is required.

### Key Changes

1. **RadioSelect widgets**: When `required=True`, no blank option is rendered
2. **CheckboxSelectMultiple widgets**: When `required=True`, no blank option is rendered
3. **Select widgets**: Behavior unchanged - blank option still rendered for required fields (backward compatibility)
4. **Non-required fields**: All widgets still get blank options to allow explicit null selection

### Implementation

```python
def __init__(self, queryset, *, empty_label="---------",
             required=True, widget=None, label=None, initial=None,
             help_text='', to_field_name=None, limit_choices_to=None,
             **kwargs):
    # Call Field.__init__ to set up the widget
    Field.__init__(
        self, required=required, widget=widget, label=label,
        initial=initial, help_text=help_text, **kwargs
    )

    # Determine empty_label based on widget type and field requirements
    from django.forms.widgets import RadioSelect, CheckboxSelectMultiple
    if required and (initial is not None or
                     isinstance(self.widget, (RadioSelect, CheckboxSelectMultiple))):
        self.empty_label = None
    else:
        self.empty_label = empty_label

    # ... rest of initialization
```

## After the Fix

Now the same form renders without the blank option:
```html
<ul id="id_data_file">
 <li>
   <label for="id_data_file_0">
     <input id="id_data_file_0" name="data_file" type="radio" value="1">
     First Data File
   </label>
 </li>
</ul>
```

No option is checked by default, properly using the inherent unfilled state of radio buttons.

## Backward Compatibility

- **Select widgets**: Unchanged behavior - blank option still appears for required fields
- **Existing RadioSelect usage**: If users explicitly set `required=False`, blank option still appears
- **Initial values**: If an initial value is provided, no blank option (existing behavior)
- **CheckboxSelectMultiple**: Already had `empty_label=None` in `ModelMultipleChoiceField.__init__`, so behavior is consistent

## Test Coverage

Added comprehensive tests in `tests/model_forms/test_modelchoicefield.py`:

1. `test_radioselect_no_empty_label_when_required` - Verifies RadioSelect doesn't show blank option when required
2. `test_radioselect_empty_label_when_not_required` - Verifies RadioSelect shows blank option when not required
3. `test_select_has_empty_label_when_required` - Verifies Select still shows blank option (backward compatibility)
4. `test_radioselect_with_initial_no_empty_label` - Verifies RadioSelect with initial value doesn't show blank option
5. `test_modelform_radioselect_blank_false` - Integration test with ModelForm

All existing tests pass, confirming backward compatibility.

## Benefits

1. **Better UX**: Radio buttons no longer show a confusing "-------" option
2. **Intuitive behavior**: Radio buttons use their natural unfilled state
3. **Consistent with CheckboxSelectMultiple**: Similar widgets behave similarly
4. **Backward compatible**: Select widgets maintain existing behavior
5. **Follows HTML semantics**: Radio button groups don't need explicit blank options
