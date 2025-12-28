from django.db import models


class NamespaceModel(models.Model):
    name = models.CharField(max_length=100)
