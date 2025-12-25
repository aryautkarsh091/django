# Example: Using the new get_inlines() Hook

This document demonstrates how to use the new `get_inlines()` hook in `ModelAdmin` to dynamically customize which inlines are displayed based on the request or model instance.

## Problem Statement

Previously, if you wanted to customize which inlines were displayed based on the request or model instance, you had to override `get_inline_instances()` and copy the entire permission checking loop. This was error-prone and violated DRY principles.

## OLD Approach (Before get_inlines() hook)

```python
from django.contrib.admin import ModelAdmin, TabularInline

class ConcertInline(TabularInline):
    model = Concert

class SongInline(TabularInline):
    model = Song

class BandAdmin(ModelAdmin):
    inlines = [ConcertInline, SongInline]

    def get_inline_instances(self, request, obj=None):
        """
        OLD WAY: You had to copy the entire permission checking loop!
        """
        inline_instances = []

        # Determine which inlines to use
        if obj:
            inlines = self.inlines
        else:
            inlines = [SongInline]

        # You had to copy all this permission checking logic!
        for inline_class in inlines:
            inline = inline_class(self.model, self.admin_site)
            if request:
                if not (inline.has_view_or_change_permission(request, obj) or
                        inline.has_add_permission(request, obj) or
                        inline.has_delete_permission(request, obj)):
                    continue
                if not inline.has_add_permission(request, obj):
                    inline.max_num = 0
            inline_instances.append(inline)

        return inline_instances
```

## NEW Approach (With get_inlines() hook)

```python
from django.contrib.admin import ModelAdmin, TabularInline

class ConcertInline(TabularInline):
    model = Concert

class SongInline(TabularInline):
    model = Song

class BandAdmin(ModelAdmin):
    inlines = [ConcertInline, SongInline]

    def get_inlines(self, request, obj=None):
        """
        NEW WAY: Clean and simple! Just return the inline classes you want.
        Permission checking is handled automatically by get_inline_instances().
        """
        if obj:  # Editing existing object
            return self.inlines
        else:  # Adding new object
            return [SongInline]
```

## More Examples

### Example 1: Show different inlines based on user permissions

```python
class ArticleAdmin(ModelAdmin):
    inlines = [CommentInline, AttachmentInline, AuditLogInline]

    def get_inlines(self, request, obj=None):
        if request.user.is_superuser:
            return self.inlines  # Show all inlines for superusers
        return [CommentInline, AttachmentInline]  # Hide audit log for regular users
```

### Example 2: Show inlines based on object state

```python
class OrderAdmin(ModelAdmin):
    inlines = [OrderItemInline, ShippingInline, InvoiceInline]

    def get_inlines(self, request, obj=None):
        if obj and obj.status == 'shipped':
            return self.inlines  # Show all inlines for shipped orders
        return [OrderItemInline]  # Only show items for new/pending orders
```

### Example 3: Conditional inlines based on feature flags

```python
class ProductAdmin(ModelAdmin):
    inlines = [ReviewInline, VariantInline, InventoryInline]

    def get_inlines(self, request, obj=None):
        inlines = [ReviewInline, VariantInline]

        if settings.ENABLE_INVENTORY_TRACKING:
            inlines.append(InventoryInline)

        return inlines
```

## Benefits

1. **No code duplication** - You don't need to copy the permission checking loop
2. **Cleaner code** - Just return the inline classes you want to use
3. **Maintainable** - Changes to permission checking logic in Django don't break your code
4. **Consistent** - Follows Django's convention for hooks (like `get_fields`, `get_fieldsets`, etc.)
5. **Backward compatible** - Existing code continues to work without changes

## See Also

- [Django Admin Documentation](https://docs.djangoproject.com/en/dev/ref/contrib/admin/)
- Other similar hooks: `get_fields()`, `get_fieldsets()`, `get_readonly_fields()`, `get_exclude()`
