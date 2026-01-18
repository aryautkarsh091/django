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

    def test_check_constraint_with_or_and_sql_generation(self):
        """
        Test that CheckConstraint with OR and AND operators generates
        SQL without fully qualified table names (for SQLite/Oracle compatibility).
        """
        # Create a test model class dynamically
        class TestConstraintModel(models.Model):
            field_1 = models.IntegerField(blank=True, null=True)
            flag = models.BooleanField(blank=False, null=False)

            class Meta:
                app_label = 'constraints'
                constraints = [
                    models.CheckConstraint(
                        check=models.Q(flag__exact=True, field_1__isnull=False) |
                              models.Q(flag__exact=False),
                        name='field_1_has_value_if_flag_set'
                    ),
                ]

        # Get the constraint
        constraint = TestConstraintModel._meta.constraints[0]

        # Generate SQL for the constraint
        from django.db import connection
        from django.db.backends.sqlite3.schema import DatabaseSchemaEditor

        # Create a schema editor without using the context manager
        schema_editor = DatabaseSchemaEditor(connection)
        check_sql = constraint._get_check_sql(TestConstraintModel, schema_editor)

        # The generated SQL should NOT contain fully qualified table names
        # It should not contain patterns like "table_name"."field_name"
        # Check for both quoted and unquoted versions
        table_name = TestConstraintModel._meta.db_table
        self.assertNotIn(f'"{table_name}"."field_1"', check_sql)
        self.assertNotIn(f'"{table_name}"."flag"', check_sql)
        # On SQLite, simple column references should be used
        self.assertIn('"field_1"', check_sql)
        self.assertIn('"flag"', check_sql)

    def test_check_constraint_nested_q_objects(self):
        """
        Test that CheckConstraint with nested Q objects (AND inside OR, OR inside AND)
        generates SQL without fully qualified table names.
        """
        # Test case 1: AND inside OR - Q(A, B) | Q(C)
        class TestModel1(models.Model):
            field_a = models.IntegerField(null=True)
            field_b = models.IntegerField(null=True)
            field_c = models.IntegerField(null=True)

            class Meta:
                app_label = 'constraints'
                constraints = [
                    models.CheckConstraint(
                        check=models.Q(field_a__isnull=False, field_b__gt=5) |
                              models.Q(field_c__lt=10),
                        name='nested_and_in_or'
                    ),
                ]

        constraint1 = TestModel1._meta.constraints[0]
        from django.db import connection
        from django.db.backends.sqlite3.schema import DatabaseSchemaEditor
        schema_editor = DatabaseSchemaEditor(connection)
        check_sql1 = constraint1._get_check_sql(TestModel1, schema_editor)

        # Should not have fully qualified table names
        table_name1 = TestModel1._meta.db_table
        self.assertNotIn(f'"{table_name1}".', check_sql1)

        # Test case 2: OR inside AND - (Q(A) | Q(B)) & Q(C)
        class TestModel2(models.Model):
            field_a = models.IntegerField(null=True)
            field_b = models.IntegerField(null=True)
            field_c = models.IntegerField(null=True)

            class Meta:
                app_label = 'constraints'
                constraints = [
                    models.CheckConstraint(
                        check=(models.Q(field_a__gt=0) | models.Q(field_b__gt=0)) &
                              models.Q(field_c__isnull=False),
                        name='nested_or_in_and'
                    ),
                ]

        constraint2 = TestModel2._meta.constraints[0]
        check_sql2 = constraint2._get_check_sql(TestModel2, schema_editor)

        # Should not have fully qualified table names
        table_name2 = TestModel2._meta.db_table
        self.assertNotIn(f'"{table_name2}".', check_sql2)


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
