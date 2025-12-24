from django.db import models


class NamespaceModel(models.Model):
    field = models.CharField(max_length=255)
