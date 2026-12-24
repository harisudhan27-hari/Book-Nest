from django.contrib import admin
from .models import Service, Booking

admin.site.site_header = "BookNest administration"

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'location', 'price', 'active')
    list_filter = ('category', 'active')
    search_fields = ('name','location')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id','user','service','start','end','hour','total','status')
    list_filter = ('status','start','service__category')
    search_fields = ('user__username','service__name')
    readonly_fields = ('user','service','total','created','start','end','hour')

    def has_add_permission(self, request):
        return False
