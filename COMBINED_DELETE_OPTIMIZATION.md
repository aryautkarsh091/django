# Combined Fast Delete Optimization

## Summary

This optimization combines multiple fast delete queries for the same database table into a single DELETE query with OR clauses, reducing the number of database roundtrips and improving performance.

## Problem

When Django's deletion collector encounters models with multiple foreign key relationships to the same target table, it would generate separate DELETE queries for each relationship. For example:

```python
class User(models.Model):
    pass

class Entry(models.Model):
    created_by = models.ForeignKey(User, models.CASCADE)
    updated_by = models.ForeignKey(User, models.CASCADE)
```

When deleting a User with related Entry objects, Django would execute:
- `DELETE FROM entry WHERE created_by_id = :id`
- `DELETE FROM entry WHERE updated_by = :id`
- `DELETE FROM user WHERE id = :id`

This resulted in multiple DELETE queries for the same table.

## Solution

The optimization groups fast delete querysets by model and combines their WHERE clauses using OR:
- `DELETE FROM entry WHERE created_by_id = :id OR updated_by = :id`
- `DELETE FROM user WHERE id = :id`

This reduces the number of queries from N+1 to 2 (where N is the number of foreign key relationships).

## Implementation

The implementation adds a `_combine_fast_deletes()` method to the `Collector` class in `django/db/models/deletion.py`:

1. Groups fast delete querysets by model
2. For querysets targeting the same model, creates a new WhereNode with OR connector
3. Combines all WHERE clauses from the individual querysets
4. Returns a list of combined querysets

## Examples

### Self-Referential Many-to-Many

```python
class Person(models.Model):
    friends = models.ManyToManyField('self')

person = Person.objects.create()
person.delete()
```

**Before:**
- `DELETE FROM person_friends WHERE from_id = :id`
- `DELETE FROM person_friends WHERE to_id = :id`
- `DELETE FROM person WHERE id = :id`

**After:**
- `DELETE FROM person_friends WHERE from_id = :id OR to_id = :id`
- `DELETE FROM person WHERE id = :id`

### Multiple Foreign Keys

```python
class Author(models.Model):
    name = models.CharField(max_length=100)

class Article(models.Model):
    created_by = models.ForeignKey(Author, models.CASCADE)
    updated_by = models.ForeignKey(Author, models.CASCADE)

author = Author.objects.create(name='John')
author.delete()
```

**Before:**
- `DELETE FROM article WHERE created_by_id = :id`
- `DELETE FROM article WHERE updated_by_id = :id`
- `DELETE FROM author WHERE id = :id`

**After:**
- `DELETE FROM article WHERE created_by_id = :id OR updated_by_id = :id`
- `DELETE FROM author WHERE id = :id`

## Performance Impact

- Reduces database roundtrips for models with multiple foreign keys
- Particularly beneficial in high-latency database connections
- No negative impact on query performance - the OR clause is efficiently handled by database query planners
- Query combining happens transparently without changing the public API

## Test Coverage

Added comprehensive tests in `tests/delete/tests.py`:
- `test_fast_delete_combined_m2m_self`: Tests M2M self-referential relationships
- `test_fast_delete_combined_multiple_fks`: Tests models with multiple FK to same target

Updated existing tests to expect the optimized query counts:
- `test_large_delete`: Updated to expect combined fast deletes
- `test_large_delete_related`: Updated to expect combined fast deletes

All existing tests pass, ensuring backward compatibility.
