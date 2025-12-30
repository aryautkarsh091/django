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
    is_parent = models.BooleanField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=models.Q(is_parent=True, age__gte=18) | models.Q(is_parent=False),
                name='parent_age_gte_18',
            ),
        ]
