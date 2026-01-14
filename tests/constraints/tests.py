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

    def test_check_constraint_with_or_and_nested_q(self):
        """Test that CheckConstraint with OR and nested AND generates correct SQL without table prefix."""
        from django.db import connection
        from django.db.backends.sqlite3.schema import DatabaseSchemaEditor

        # Create a test model with the problematic constraint
        class TestModel1(models.Model):
            field_1 = models.IntegerField(blank=True, null=True)
            flag = models.BooleanField(blank=False, null=False)

            class Meta:
                app_label = 'constraints'

        # Create constraint with OR and AND combination
        constraint = models.CheckConstraint(
            check=models.Q(flag__exact=True, field_1__isnull=False) | models.Q(flag__exact=False),
            name='field_1_has_value_if_flag_set'
        )

        # Get the generated SQL (without using context manager which requires transaction)
        schema_editor = DatabaseSchemaEditor(connection, collect_sql=True, atomic=False)
        check_sql = constraint._get_check_sql(TestModel1, schema_editor)

        # The SQL should not contain any table name references
        # It should look like: (("field_1" IS NOT NULL AND "flag" = 1) OR "flag" = 0)
        # Not like: (("test_table"."field_1" IS NOT NULL AND "test_table"."flag" = 1) OR "flag" = 0)
        self.assertNotIn('TestModel', check_sql)
        self.assertNotIn('constraints_testmodel', check_sql.lower())

        # Verify that field references don't have table qualifiers
        # The pattern we're checking for is: table.column or "table"."column"
        import re
        # Check for patterns like: word.field_1 or "word"."field_1"
        table_qualified_pattern = r'(?:\w+\.field_1|"\w+"\."\w+")'
        matches = re.findall(table_qualified_pattern, check_sql)
        self.assertEqual(matches, [],
            f"Found table-qualified field references in check constraint SQL: {matches}")

        # Positive check: ensure the fields ARE present without table prefix
        self.assertIn('field_1', check_sql)
        self.assertIn('flag', check_sql)

    def test_check_constraint_complex_q_objects(self):
        """Test CheckConstraint with various complex Q object combinations."""
        from django.db import connection
        from django.db.backends.sqlite3.schema import DatabaseSchemaEditor

        class TestModel2(models.Model):
            field_1 = models.IntegerField(blank=True, null=True)
            field_2 = models.IntegerField(blank=True, null=True)
            flag = models.BooleanField(blank=False, null=False)

            class Meta:
                app_label = 'constraints'

        schema_editor = DatabaseSchemaEditor(connection, collect_sql=True, atomic=False)

        # Test case 1: Nested AND inside OR
        constraint1 = models.CheckConstraint(
            check=models.Q(field_1__isnull=False, field_2__isnull=False) | models.Q(flag=True),
            name='test1'
        )
        check_sql1 = constraint1._get_check_sql(TestModel2, schema_editor)
        self.assertNotIn('testmodel', check_sql1.lower())

        # Test case 2: Multiple nested Q objects
        constraint2 = models.CheckConstraint(
            check=(models.Q(field_1__gt=0) & models.Q(field_2__gt=0)) | models.Q(flag=False),
            name='test2'
        )
        check_sql2 = constraint2._get_check_sql(TestModel2, schema_editor)
        self.assertNotIn('testmodel', check_sql2.lower())

        # Test case 3: Triple nesting
        constraint3 = models.CheckConstraint(
            check=models.Q(
                models.Q(field_1__isnull=False) & models.Q(field_2__isnull=False)
            ) | models.Q(flag=True),
            name='test3'
        )
        check_sql3 = constraint3._get_check_sql(TestModel2, schema_editor)
        self.assertNotIn('testmodel', check_sql3.lower())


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
