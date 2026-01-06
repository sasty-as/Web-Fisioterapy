from django.contrib import admin
from .models import Berita

@admin.register(Berita)
class BeritaAdmin(admin.ModelAdmin):
    list_display = ('judul', 'penulis', 'tanggal_publish', 'status')
    list_filter = ('status', 'tanggal_publish')
    search_fields = ('judul', 'isi_berita')
    prepopulated_fields = {'slug': ('judul',)}
    
    fieldsets = (
        (None, {
            'fields': ('judul', 'slug', 'isi_berita', 'gambar')
        }),
        ('Informasi Lain', {
            'fields': ('penulis', 'status', 'tanggal_publish')
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not obj.penulis_id:
            obj.penulis = request.user
        super().save_model(request, obj, form, change)