# Fix for ManyToMany Inline Permission Bug

## Problem Description

Admin inlines for auto-created ManyToManyFields were editable even when the user only had view permission on the related model. This was a regression where users with view-only permissions could add, change, and delete items through ManyToMany inlines.

### Example Case
```python
class Photo(models.Model):
    pass

class Report(models.Model):
    photos = models.ManyToManyField(Photo)

class ReportPhotoInlineModelAdmin(admin.TabularInline):
    model = Report.photos.through
    show_change_link = True
```

**Before the fix:** A user with only `view_photo` permission could add/remove photos from reports through the inline.

**After the fix:** A user needs `change_photo` permission to add/remove photos through the inline.

## Root Cause

The `InlineModelAdmin` class in `django/contrib/admin/options.py` had three methods that incorrectly checked permissions for auto-created ManyToMany intermediate models:

1. `has_add_permission()` (line 2114)
2. `has_change_permission()` (line 2131)
3. `has_delete_permission()` (line 2148)

All three methods were calling `self.has_view_permission(request, obj)` for auto-created intermediate models, which meant that having view permission on the related model was sufficient to perform add/change/delete operations on the inline.

## Solution

Modified the three permission methods to check for `change` permission on the related model instead of just `view` permission. This is the correct behavior because:

1. ManyToMany relationships are modified by changing the parent object
2. To add/remove items from a ManyToMany field, the user should have change permission on the related model
3. View permission should only allow viewing the inline, not editing it

### Changes Made

**File:** `django/contrib/admin/options.py`

#### 1. `has_add_permission()` (lines 2114-2129)
Changed from checking `has_view_permission` to checking for `change` permission on the target model.

#### 2. `has_change_permission()` (lines 2131-2146)
Changed from checking `has_view_permission` to checking for `change` permission on the target model.

#### 3. `has_delete_permission()` (lines 2148-2163)
Changed from checking `has_view_permission` to checking for `change` permission on the target model.

All three methods now:
1. Find the target model of the ManyToMany relationship (not the parent model)
2. Check if the user has `change` permission on that target model
3. Return the result of that permission check

## Test Coverage

Added comprehensive test case `test_m2m_inline_permissions_with_view_only()` in `tests/admin_inlines/tests.py` (TestInlinePermissions class) that:

1. Creates a user with only `view_book` permission
2. Verifies that the inline formset does NOT have add/change/delete permissions
3. Verifies that the inline formset DOES have view permission
4. Creates a user with `change_book` permission
5. Verifies that this user DOES have add/change/delete permissions on the inline

## Test Results

All tests pass successfully:
- ✅ New test: `test_m2m_inline_permissions_with_view_only` - PASS
- ✅ All TestInlinePermissions tests (14 tests) - PASS
- ✅ All admin_inlines tests (54 tests) - PASS
- ✅ All admin_views tests (302 tests) - PASS

## Migration Impact

This fix affects any Django project where:
1. Users have view-only permissions on models involved in ManyToMany relationships
2. Those models are displayed as inlines in the admin

**Before:** Users with view permission could incorrectly edit ManyToMany inlines.
**After:** Users need change permission to edit ManyToMany inlines (correct behavior).

This is a security fix and might require updating permission assignments in existing projects, but it corrects the permission model to match expected behavior and documentation.

## References

- Original issue: https://code.djangoproject.com/ticket/8060#comment:34
- Related models: Auto-created ManyToManyField through models
- Django version: 3.0.dev20190330165530
