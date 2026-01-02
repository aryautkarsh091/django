from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, models
from django.db.models.constraints import BaseConstraint
from django.test import SimpleTestCase, TestCase, skipUnlessDBFeature

from .models import Product


def get_constraints(table):
    with connection.cursor() as cursor:
        return connection.introspection.get_constraints(cursor, table)


class BaseConstraintTests(SimpleTestCase):
    def test_constraint_sql(self):
        c = BaseConstraint('name')
        msg = 'This method must be implemented by a subclass.'
        with self.assertRaisesMessage(NotImplementedError, msg):
            c.constraint_sql(None, None)

    def test_create_sql(self):
        c = BaseConstraint('name')
        msg = 'This method must be implemented by a subclass.'
        with self.assertRaisesMessage(NotImplementedError, msg):
            c.create_sql(None, None)

    def test_remove_sql(self):
        c = BaseConstraint('name')
        msg = 'This method must be implemented by a subclass.'
        with self.assertRaisesMessage(NotImplementedError, msg):
            c.remove_sql(None, None)


class CheckConstraintTests(TestCase):
    def test_eq(self):
        check1 = models.Q(price__gt=models.F('discounted_price'))
        check2 = models.Q(price__lt=models.F('discounted_price'))
        self.assertEqual(
            models.CheckConstraint(check=check1, name='price'),
            models.CheckConstraint(check=check1, name='price'),
        )
        self.assertNotEqual(
            models.CheckConstraint(check=check1, name='price'),
            models.CheckConstraint(check=check1, name='price2'),
        )
        self.assertNotEqual(
            models.CheckConstraint(check=check1, name='price'),
            models.CheckConstraint(check=check2, name='price'),
        )
        self.assertNotEqual(models.CheckConstraint(check=check1, name='price'), 1)

    def test_repr(self):
        check = models.Q(price__gt=models.F('discounted_price'))
        name = 'price_gt_discounted_price'
        constraint = models.CheckConstraint(check=check, name=name)
        self.assertEqual(
            repr(constraint),
            "<CheckConstraint: check='{}' name='{}'>".format(check, name),
        )

    def test_deconstruction(self):
        check = models.Q(price__gt=models.F('discounted_price'))
        name = 'price_gt_discounted_price'
        constraint = models.CheckConstraint(check=check, name=name)
        path, args, kwargs = constraint.deconstruct()
        self.assertEqual(path, 'django.db.models.CheckConstraint')
        self.assertEqual(args, ())
        self.assertEqual(kwargs, {'check': check, 'name': name})

    @skipUnlessDBFeature('supports_table_check_constraints')
    def test_database_constraint(self):
        Product.objects.create(name='Valid', price=10, discounted_price=5)
        with self.assertRaises(IntegrityError):
            Product.objects.create(name='Invalid', price=10, discounted_price=20)

    @skipUnlessDBFeature('supports_table_check_constraints')
    def test_name(self):
        constraints = get_constraints(Product._meta.db_table)
        expected_name = 'price_gt_discounted_price'
        self.assertIn(expected_name, constraints)

    def test_check_constraint_with_or_operator(self):
        """
        Test that CheckConstraint with OR operator generates correct SQL
        without table prefixes in the constraint definition.

        This is a regression test for the issue where nested Q objects with
        OR operators would generate incorrect SQL with table prefixes in some
        parts of the constraint.
        """
        from django.db import models as db_models
        from django.db.models.sql.query import Query
        from django.db.models.base import ModelBase

        # Create a temporary model similar to the issue description
        TempModel = ModelBase(
            '__TestCheckConstraintOrOperator__',
            (db_models.Model,),
            {
                '__module__': 'constraints.tests',
                'field_1': db_models.IntegerField(blank=True, null=True),
                'flag': db_models.BooleanField(blank=False, null=False),
                'Meta': type('Meta', (), {
                    'app_label': 'constraints',
                    'apps': Product._meta.apps,
                })
            }
        )

        # Create the constraint from the issue
        # This uses a combination of AND (inside the first Q) and OR (between Qs)
        constraint = db_models.CheckConstraint(
            check=db_models.Q(flag__exact=True, field_1__isnull=False) |
                  db_models.Q(flag__exact=False),
            name='field_1_has_value_if_flag_set'
        )

        # Get the SQL for the constraint using build_where
        query = Query(model=TempModel)
        where = query.build_where(constraint.check)
        compiler = query.get_compiler(connection=connection)
        sql, params = where.as_sql(compiler, connection)

        # The SQL should not contain table name prefixes anywhere
        # It should look like: (("field_1" IS NOT NULL AND "flag" = %s) OR "flag" = %s)
        # Not like: (("table_name"."field_1" IS NOT NULL AND "table_name"."flag" = %s) OR "flag" = %s)

        # Check that no part of the SQL contains table prefixes (table.field format)
        # We check for the pattern "word"."field" which indicates a table prefix
        import re
        table_prefix_pattern = r'"[^"]+"\."field_1"|"[^"]+"\."flag"'
        self.assertIsNone(re.search(table_prefix_pattern, sql),
                         f"Found table prefix in SQL: {sql}")

        # Verify the fields are referenced without table prefix
        self.assertIn('"field_1"', sql)
        self.assertIn('"flag"', sql)

    def test_check_constraint_with_nested_q_objects(self):
        """
        Test that CheckConstraint with multiple levels of nested Q objects
        generates correct SQL without table prefixes.
        """
        from django.db import models as db_models
        from django.db.models.sql.query import Query
        from django.db.models.base import ModelBase

        TempModel = ModelBase(
            '__TestCheckConstraintNestedQ__',
            (db_models.Model,),
            {
                '__module__': 'constraints.tests',
                'field_1': db_models.IntegerField(blank=True, null=True),
                'field_2': db_models.IntegerField(blank=True, null=True),
                'flag': db_models.BooleanField(blank=False, null=False),
                'Meta': type('Meta', (), {
                    'app_label': 'constraints',
                    'apps': Product._meta.apps,
                })
            }
        )

        # Create a complex nested constraint: (A AND B) OR (C AND (D OR E))
        constraint = db_models.CheckConstraint(
            check=(
                db_models.Q(flag=True, field_1__isnull=False) |
                (db_models.Q(flag=False) & (db_models.Q(field_2__gt=0) | db_models.Q(field_2__lt=-10)))
            ),
            name='complex_nested_check'
        )

        query = Query(model=TempModel)
        where = query.build_where(constraint.check)
        compiler = query.get_compiler(connection=connection)
        sql, params = where.as_sql(compiler, connection)

        # Verify no table prefixes anywhere in the generated SQL
        import re
        table_prefix_pattern = r'"[^"]+"\."field_1"|"[^"]+"\."field_2"|"[^"]+"\."flag"'
        self.assertIsNone(re.search(table_prefix_pattern, sql),
                         f"Found table prefix in SQL: {sql}")

        # Verify the fields are referenced correctly
        self.assertIn('"field_1"', sql)
        self.assertIn('"field_2"', sql)
        self.assertIn('"flag"', sql)


class UniqueConstraintTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.p1, cls.p2 = Product.objects.bulk_create([
            Product(name='p1', color='red'),
            Product(name='p2'),
        ])

    def test_eq(self):
        self.assertEqual(
            models.UniqueConstraint(fields=['foo', 'bar'], name='unique'),
            models.UniqueConstraint(fields=['foo', 'bar'], name='unique'),
        )
        self.assertNotEqual(
            models.UniqueConstraint(fields=['foo', 'bar'], name='unique'),
            models.UniqueConstraint(fields=['foo', 'bar'], name='unique2'),
        )
        self.assertNotEqual(
            models.UniqueConstraint(fields=['foo', 'bar'], name='unique'),
            models.UniqueConstraint(fields=['foo', 'baz'], name='unique'),
        )
        self.assertNotEqual(models.UniqueConstraint(fields=['foo', 'bar'], name='unique'), 1)

    def test_eq_with_condition(self):
        self.assertEqual(
            models.UniqueConstraint(
                fields=['foo', 'bar'], name='unique',
                condition=models.Q(foo=models.F('bar'))
            ),
            models.UniqueConstraint(
                fields=['foo', 'bar'], name='unique',
                condition=models.Q(foo=models.F('bar'))),
        )
        self.assertNotEqual(
            models.UniqueConstraint(
                fields=['foo', 'bar'],
                name='unique',
                condition=models.Q(foo=models.F('bar'))
            ),
            models.UniqueConstraint(
                fields=['foo', 'bar'],
                name='unique',
                condition=models.Q(foo=models.F('baz'))
            ),
        )

    def test_repr(self):
        fields = ['foo', 'bar']
        name = 'unique_fields'
        constraint = models.UniqueConstraint(fields=fields, name=name)
        self.assertEqual(
            repr(constraint),
            "<UniqueConstraint: fields=('foo', 'bar') name='unique_fields'>",
        )

    def test_repr_with_condition(self):
        constraint = models.UniqueConstraint(
            fields=['foo', 'bar'],
            name='unique_fields',
            condition=models.Q(foo=models.F('bar')),
        )
        self.assertEqual(
            repr(constraint),
            "<UniqueConstraint: fields=('foo', 'bar') name='unique_fields' "
            "condition=(AND: ('foo', F(bar)))>",
        )

    def test_deconstruction(self):
        fields = ['foo', 'bar']
        name = 'unique_fields'
        constraint = models.UniqueConstraint(fields=fields, name=name)
        path, args, kwargs = constraint.deconstruct()
        self.assertEqual(path, 'django.db.models.UniqueConstraint')
        self.assertEqual(args, ())
        self.assertEqual(kwargs, {'fields': tuple(fields), 'name': name})

    def test_deconstruction_with_condition(self):
        fields = ['foo', 'bar']
        name = 'unique_fields'
        condition = models.Q(foo=models.F('bar'))
        constraint = models.UniqueConstraint(fields=fields, name=name, condition=condition)
        path, args, kwargs = constraint.deconstruct()
        self.assertEqual(path, 'django.db.models.UniqueConstraint')
        self.assertEqual(args, ())
        self.assertEqual(kwargs, {'fields': tuple(fields), 'name': name, 'condition': condition})

    def test_database_constraint(self):
        with self.assertRaises(IntegrityError):
            Product.objects.create(name=self.p1.name, color=self.p1.color)

    def test_model_validation(self):
        with self.assertRaisesMessage(ValidationError, 'Product with this Name and Color already exists.'):
            Product(name=self.p1.name, color=self.p1.color).validate_unique()

    def test_model_validation_with_condition(self):
        """Partial unique constraints are ignored by Model.validate_unique()."""
        Product(name=self.p1.name, color='blue').validate_unique()
        Product(name=self.p2.name).validate_unique()

    def test_name(self):
        constraints = get_constraints(Product._meta.db_table)
        expected_name = 'name_color_uniq'
        self.assertIn(expected_name, constraints)

    def test_condition_must_be_q(self):
        with self.assertRaisesMessage(ValueError, 'UniqueConstraint.condition must be a Q instance.'):
            models.UniqueConstraint(name='uniq', fields=['name'], condition='invalid')
