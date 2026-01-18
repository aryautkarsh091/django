#!/usr/bin/env python
"""
Test the original issue from the bug report:
When the given expr is a constant expression (e.g., Value(3)), Django generates
an SQL query that contains this constant expression in its GROUP BY clause.
"""
import os
import sys
import django

# Add tests to path so we can use test models
sys.path.insert(0, 'tests')
os.environ['DJANGO_SETTINGS_MODULE'] = 'tests.test_sqlite'
django.setup()

from django.db.models import ExpressionWrapper, IntegerField, Sum, Value
from django.db import connection
from django.test.utils import CaptureQueriesContext

# Import after django setup
from expressions.models import Company, Employee

# Create test data
Company.objects.all().delete()
Employee.objects.all().delete()

ceo1 = Employee.objects.create(firstname='Joe', lastname='Smith', salary=10)
ceo2 = Employee.objects.create(firstname='Frank', lastname='Meyer', salary=20)
ceo3 = Employee.objects.create(firstname='Max', lastname='Mustermann', salary=30)

Company.objects.create(name='Example Inc.', num_employees=100, num_chairs=5, ceo=ceo1)
Company.objects.create(name='Foobar Ltd.', num_employees=200, num_chairs=4, ceo=ceo2)
Company.objects.create(name='Test GmbH', num_employees=300, num_chairs=1, ceo=ceo3)

def execQuery(expr):
    """Function from the bug report"""
    expr = ExpressionWrapper(expr, output_field=IntegerField())
    return Company.objects.annotate(expr_res=expr).values('expr_res', 'name').annotate(sum=Sum('num_employees'))

print("=" * 80)
print("Testing the original issue from the bug report")
print("=" * 80)
print()

# Test with constant expression
print("Test: execQuery(Value(3))")
print("-" * 80)

with CaptureQueriesContext(connection) as context:
    result = list(execQuery(Value(3)))

sql = context.queries[0]['sql']
print("Generated SQL:")
print(sql)
print()

print("Results:")
for item in result:
    print(f"  name={item['name']}, expr_res={item['expr_res']}, sum={item['sum']}")
print()

# Verify the constant is NOT in GROUP BY
# In SQLite, the GROUP BY will be like: GROUP BY "expressions_company"."name"
# It should NOT include the constant value 3
if 'GROUP BY' in sql:
    # Extract the GROUP BY clause
    group_by_start = sql.find('GROUP BY')
    group_by_clause = sql[group_by_start:sql.find('ORDER BY') if 'ORDER BY' in sql else len(sql)]
    print(f"GROUP BY clause: {group_by_clause}")

    # Check that it doesn't contain the constant
    # The constant should be in SELECT but not in GROUP BY
    if ' 3 ' in group_by_clause or ',3,' in group_by_clause or ' 3,' in group_by_clause or ',3 ' in group_by_clause:
        print("❌ ERROR: Constant value 3 found in GROUP BY clause!")
        sys.exit(1)
    else:
        print("✓ SUCCESS: Constant value 3 is NOT in GROUP BY clause")
else:
    print("Note: No GROUP BY clause found (might be optimized by database)")

print()
print("=" * 80)
print("Test completed successfully!")
print("=" * 80)
