from django.contrib.auth.models import User
from django.db import models


class Band(models.Model):
    name = models.CharField(max_length=100)
    bio = models.TextField()
    sign_date = models.DateField()

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name


class Song(models.Model):
    name = models.CharField(max_length=100)
    band = models.ForeignKey(Band, models.CASCADE)
    featuring = models.ManyToManyField(Band, related_name='featured')

    def __str__(self):
        return self.name


class Concert(models.Model):
    main_band = models.ForeignKey(Band, models.CASCADE, related_name='main_concerts')
    opening_band = models.ForeignKey(Band, models.CASCADE, related_name='opening_concerts', blank=True)
    day = models.CharField(max_length=3, choices=((1, 'Fri'), (2, 'Sat')))
    transport = models.CharField(max_length=100, choices=(
        (1, 'Plane'),
        (2, 'Train'),
        (3, 'Bus')
    ), blank=True)


class ValidationTestModel(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField()
    users = models.ManyToManyField(User)
    state = models.CharField(max_length=2, choices=(("CO", "Colorado"), ("WA", "Washington")))
    is_active = models.BooleanField(default=False)
    pub_date = models.DateTimeField()
    band = models.ForeignKey(Band, models.CASCADE)
    best_friend = models.OneToOneField(User, models.CASCADE, related_name='best_friend')
    # This field is intentionally 2 characters long (#16080).
    no = models.IntegerField(verbose_name="Number", blank=True, null=True)

    def decade_published_in(self):
        return self.pub_date.strftime('%Y')[:3] + "0's"


class ValidationTestInlineModel(models.Model):
    parent = models.ForeignKey(ValidationTestModel, models.CASCADE)


class DescriptorField(models.IntegerField):
    """
    A custom field that mimics the behavior of django-positions PositionField.
    It raises an exception when accessed on the model class (not instance),
    making hasattr(model, field_name) return False.
    """
    def __get__(self, instance, owner):
        if instance is None:
            # Accessing from the model class, not an instance
            raise AttributeError("Field is only accessible via instances")
        return super().__get__(instance, owner)


class ModelWithDescriptorField(models.Model):
    name = models.CharField(max_length=100)
    order = DescriptorField(default=0)


class DescriptorM2MField(models.ManyToManyField):
    """
    A ManyToManyField descriptor that raises AttributeError when accessed
    on the model class (not an instance). This tests that we properly check
    for ManyToManyField even when hasattr(model, field_name) returns False.
    """
    def __get__(self, instance, owner):
        if instance is None:
            # Accessing from the model class, not an instance
            raise AttributeError("Field is only accessible via instances")
        return super().__get__(instance, owner)


class ModelWithDescriptorM2M(models.Model):
    name = models.CharField(max_length=100)
    users = DescriptorM2MField(User)
