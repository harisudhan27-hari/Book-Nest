import json
from datetime import date, timedelta
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.db import transaction, IntegrityError
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils import timezone
from .models import Service, Booking


def error(message):
    return JsonResponse({'error':message}, status=400)


@ensure_csrf_cookie
def api(request, action):
    user = request.user
    if action == 'availability' and request.method == 'POST':
        try:
            day = date.fromisoformat(json.loads(request.body)['day'])
        except (TypeError, KeyError, ValueError):
            return error('Choose a date.')
        now = timezone.localtime()
        hours = [h for h in range(9,20) if day > now.date() or
                 (day == now.date() and h > now.hour)]
        slots = {pk: hours.copy() if category == 'Barber Shop' else [None]
                 for pk, category in Service.objects.filter(active=True).values_list('pk','category')}
        for pk, hour in Booking.objects.filter(status='Confirmed', start__lte=day,
                end__gt=day).values_list('service_id','hour'):
            if hour in slots.get(pk, []):
                slots[pk].remove(hour)
        return JsonResponse(slots)
    if action == 'data' and request.method == 'GET':
        reservations = []
        if user.is_authenticated:
            reservations = list(user.booking_set.order_by('-created').values(
                'id','start','end','hour','total','status','service_id','service__name','service__category','service__location'))
        return JsonResponse(dict(user=user.get_username(), staff=user.is_staff,
            services=[{**s, 'photo':s['photo'].removeprefix('http://localhost:8000') if s['photo'].startswith('http://localhost:8000/static/photos/') else s['photo']} for s in Service.objects.filter(active=True).order_by('pk').values()],
            bookings=reservations, today=timezone.localdate()))
    if request.method != 'POST':
        return error('POST required')
    try:
        data = json.loads(request.body)
        if not isinstance(data,dict) or not all(isinstance(v,str) for v in data.values()):
            return error('Invalid fields')
        if action == 'register':
            form = UserCreationForm(data)
            if not form.is_valid():
                return error(next(iter(form.errors.values()))[0])
            login(request, form.save())
        elif action == 'login':
            account = authenticate(request, username=data['username'], password=data['password'])
            if not account:
                return error('Incorrect username or password.')
            login(request,account)
        elif action == 'logout':
            logout(request)
        elif not user.is_authenticated:
            return error('Please log in.')
        elif action == 'cancel':
            if not user.booking_set.filter(pk=int(data['id']), status='Confirmed', start__gte=timezone.localdate()).update(status='Cancelled'):
                return error('Cannot cancel this booking.')
        elif action == 'book':
            with transaction.atomic():
                service = Service.objects.select_for_update().get(pk=int(data['id']),active=True)
                start = date.fromisoformat(data['start'])
                end = date.fromisoformat(data['end']) if service.category == 'Hotel' else start+timedelta(days=1)
                hour = int(data['hour']) if service.category == 'Barber Shop' else None
                item = Booking(user=user,service=service,start=start,end=end,hour=hour,
                    total=service.price*(end-start).days)
                if str(item.total) != data['total']:
                    return error('The price changed. Refresh before booking.')
                item.full_clean()
                item.save()
        else:
            return error('Unknown action.')
        return JsonResponse({'ok':True})
    except ValidationError as exc:
        return error(exc.messages[0])
    except (KeyError, ValueError, OverflowError, IntegrityError, Service.DoesNotExist):
        return error('Check your details and try again.')


