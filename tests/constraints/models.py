from django.db import models


class Product(models.Model):
    name = models.CharField(max_length=255)
    color = models.CharField(max_length=32, null=True)
    price = models.IntegerField(null=True)
    discounted_price = models.IntegerField(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=models.Q(price__gt=models.F('discounted_price')),
                name='price_gt_discounted_price',
            ),
            models.UniqueConstraint(fields=['name', 'color'], name='name_color_uniq'),
            models.UniqueConstraint(
                fields=['name'],
                name='name_without_color_uniq',
                condition=models.Q(color__isnull=True),
            ),
        ]


class ChildModel(models.Model):
    age = models.IntegerField()
    parent_contact = models.CharField(max_length=100, null=True, blank=True)
    is_adult = models.BooleanField(default=False)

    class Meta:
        constraints = [
            # This constraint combines OR and AND operators
            # Previously this would generate incorrect SQL on SQLite/Oracle with
            # table-qualified column names in the constraint
            models.CheckConstraint(
                check=(
                    models.Q(is_adult=True, parent_contact__isnull=False) |
                    models.Q(is_adult=False)
                ),
                name='adult_has_parent_contact',
            ),
        ]
