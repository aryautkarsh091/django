from django.contrib.auth.models import User
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100)


class CategoryInfo(models.Model):
    category = models.OneToOneField(Category, models.CASCADE)


# Models for SimpleLazyObject with nested subquery annotation test
class A(models.Model):
    pass


class B(models.Model):
    a = models.ForeignKey(A, on_delete=models.CASCADE)


class C(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
