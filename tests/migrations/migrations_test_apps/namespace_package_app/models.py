from django.db import models


class Author(models.Model):
    name = models.CharField(max_length=255)

    class Meta:
        app_label = "namespace_package_app"
