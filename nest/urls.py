from django.contrib import admin
from django.urls import path
from django.views.generic import TemplateView
from bookings.views import api

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/<str:action>/', api),
    path('', TemplateView.as_view(template_name='index.html')),
]
