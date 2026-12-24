from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.models import User
from .models import Booking


class Reservations(TestCase):
    fixtures = ['sample.json']

    def test_slots(self):
        self.client.force_login(User.objects.create_user('guest1'))
        start = timezone.localdate() + timedelta(days=2)
        for pk, price in [(1,450), (2,8400), (3,65000)]:
            payload = dict(id=str(pk), start=str(start), hour='10',
                           end=str(start+timedelta(days=2)),total=str(price))
            def book():
                return self.client.post('/api/book/',payload,content_type='application/json')
            self.assertEqual(book().status_code,200)
            self.assertEqual(book().status_code,400)
            slots = self.client.post('/api/availability/',{'day':str(start)},content_type='application/json').json()
            self.assertEqual(len(slots[str(pk)]),10 if pk==1 else 0)
            if pk==2:
                payload.update(start=str(start+timedelta(days=1)),total='4200')
                self.assertEqual(book().status_code,400)
        self.assertEqual(Booking.objects.count(),3)
        self.client.force_login(User.objects.create_user('guest2'))
        self.assertEqual(self.client.get('/api/data/').json()['bookings'],[])
        self.assertEqual(self.client.post('/api/cancel/',{'id':str(Booking.objects.first().id)},content_type='application/json').status_code,400)

