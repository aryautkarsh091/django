from django.contrib.auth.models import User
from django.db import models


class InstanceOnlyDescriptorField(models.IntegerField):
    """
    A custom field that behaves like PositionField - raises AttributeError
    when accessed via the model class, but works on instances.
    """
    def __get__(self, instance, owner=None):
        if instance is None:
            # This simulates the behavior that causes the bug
            raise AttributeError("This field is only accessible via instance.")
        # Return the value from instance's __dict__
        return instance.__dict__.get(self.name, 0)

    def __set__(self, instance, value):
        instance.__dict__[self.name] = value


class NoneReturningDescriptorField(models.IntegerField):
    """
    A descriptor that returns None when accessed on the model class.
    This is the case from bug #28490.
    """
    def __get__(self, instance, owner=None):
        if instance is None:
            # Return None when accessed on class (bug #28490 case)
            return None
        return instance.__dict__.get(self.name, 0)

    def __set__(self, instance, value):
        instance.__dict__[self.name] = value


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


class FieldListDisplayModel(models.Model):
    """
    Model to test various field types and descriptors in list_display.
    """
    name = models.CharField(max_length=100)
    # Simulate a PositionField or similar descriptor that's only accessible on instances
    position = InstanceOnlyDescriptorField()
    # Field that returns None when accessed on the model class (bug #28490)
    nullable_field = NoneReturningDescriptorField()
    # M2M field for testing
    users = models.ManyToManyField(User)
