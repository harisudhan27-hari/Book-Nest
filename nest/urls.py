import json
from django.conf import settings
from django.contrib import admin
from django.http import JsonResponse
from django.urls import path
from django.utils import timezone
from django.views.generic import TemplateView
from bookings.views import api


def catalogue(request, action=None):
    if action != 'data' or request.method != 'GET':
        return JsonResponse({'error': 'Bookings and accounts are unavailable in preview.'}, status=503)
    rows = json.loads((settings.BASE_DIR / 'sample.json').read_text(encoding='utf-8'))
    services = [
        {**row['fields'], 'id': row['pk'],
         'photo': row['fields']['photo'].removeprefix('http://localhost:8000')}
        for row in rows if row['model'] == 'bookings.service'
    ]
    return JsonResponse(dict(preview=True, services=services, today=timezone.localdate(),
                             user='', staff=False, bookings=[]))


urlpatterns = [path('', TemplateView.as_view(template_name='index.html'))]
if settings.CATALOG_ONLY:
    urlpatterns += [path('api/<str:action>/', catalogue), path('admin/', catalogue)]
else:
    urlpatterns += [path('api/<str:action>/', api), path('admin/', admin.site.urls)]
