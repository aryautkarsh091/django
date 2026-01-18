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


# A descriptor that mimics the behavior of django-positions PositionField
# It raises an exception when accessed on the model class (not instance)
class DescriptorReturnsNone:
    """
    A descriptor that raises an AttributeError when accessed on the model class,
    similar to django-positions PositionField behavior.
    """
    def __get__(self, instance, owner):
        if instance is None:
            # Accessing on the model class raises AttributeError
            raise AttributeError("This field is only accessible via model instances")
        return getattr(instance, self.field_name, None)

    def __set__(self, instance, value):
        setattr(instance, self.field_name, value)


class DescriptorReturnsNoneField(models.IntegerField):
    """
    A custom field that uses the DescriptorReturnsNone descriptor.
    """
    def contribute_to_class(self, cls, name):
        super().contribute_to_class(cls, name)
        setattr(cls, name, DescriptorReturnsNone())


class ValidationTestModelWithDescriptorField(models.Model):
    """
    Model for testing fields that raise exceptions when accessed on the model class.
    """
    name = models.CharField(max_length=100)
    # This field mimics the behavior of django-positions PositionField
    order = DescriptorReturnsNoneField()
