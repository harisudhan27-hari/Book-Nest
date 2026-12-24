from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta


class Service(models.Model):
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=16, choices=[
        ('Barber Shop','Barber Shop'), ('Hotel','Hotel'), ('Function Hall','Function Hall')])
    location = models.CharField(max_length=120)
    photo = models.URLField(max_length=600, help_text="Enter an image URL or leave blank for a category photo.", blank=True)
    price = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    rating = models.FloatField(default=0, validators=[MinValueValidator(0), MaxValueValidator(5)])
    description = models.TextField()
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

    def clean(self):
        if self.pk and Service.objects.filter(pk=self.pk).exclude(category=self.category).exists() and self.booking_set.exists():
            raise ValidationError("Create a new listing to change category after a booking.")


class Booking(models.Model):
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    start = models.DateField()
    end = models.DateField(help_text="Exclusive end date")
    hour = models.IntegerField(null=True, blank=True)
    status = models.CharField(max_length=12, default='Confirmed', choices=[
        ('Confirmed','Confirmed'), ('Cancelled','Cancelled'), ('Completed','Completed')])
    total = models.PositiveIntegerField()
    created = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.status != 'Confirmed' or not self.service_id or not self.start or not self.end:
            return
        service = Service.objects.select_for_update().get(pk=self.service_id)
        now = timezone.localtime()
        barber = service.category == 'Barber Shop'
        days = (self.end-self.start).days
        if not 1 <= days <= (30 if service.category == 'Hotel' else 1):
            raise ValidationError('Choose a valid date range of up to 30 nights for hotels or one day for other services.')
        if barber and self.hour not in range(9,20) or not barber and self.hour is not None:
            raise ValidationError('Choose a valid appointment time.')
        if not self.pk and (not service.active or self.start < now.date() or
                barber and self.start == now.date() and self.hour <= now.hour):
            raise ValidationError('This slot is unavailable. Choose a future date or time.')
        conflict = Booking.objects.filter(service=service, status='Confirmed',
            start__lt=self.end, end__gt=self.start, hour=self.hour).exclude(pk=self.pk)
        if conflict.exists():
            raise ValidationError('Already reserved. Choose another date or time.')

