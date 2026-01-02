from django.contrib import admin
from .models import Photo

@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display = ('title', 'uploader', 'capture_date', 'has_complete_metadata', 'created_at')
    list_filter = ('created_at', 'capture_date', 'uploader')
    search_fields = ('title', 'description', 'uploader__username')

