from django.contrib import admin
from django.utils.html import format_html
from .models import Berita
from django.utils import timezone

@admin.register(Berita)
class BeritaAdmin(admin.ModelAdmin):
    # Field yang ditampilkan di list view admin
    list_display = ('judul', 'penulis', 'tanggal_publish', 'status', 'published_recently', 'gambar_preview')
    
    # Filter sidebar
    list_filter = ('status', 'tanggal_publish', 'penulis')
    
    # Search fields
    search_fields = ('judul', 'isi_berita', 'penulis__username')
    
    # Prepopulated fields
    prepopulated_fields = {'slug': ('judul',)}
    
    # Pagination
    list_per_page = 20
    
    # Date hierarchy
    date_hierarchy = 'tanggal_publish'
    
    # Field yang ditampilkan di form
    fieldsets = (
        ('Informasi Dasar', {
            'fields': ('judul', 'slug', 'isi_berita')
        }),
        ('Metadata', {
            'fields': ('gambar', 'penulis', 'status', 'tanggal_publish')
        }),
    )
    
    # Field yang hanya bisa dilihat, tidak bisa diedit
    readonly_fields = ('created_at', 'updated_at')
    
    # Custom action untuk admin
    actions = ['make_published', 'make_draft']
    
    def gambar_preview(self, obj):
        """Menampilkan preview gambar di list view admin"""
        if obj.gambar:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.gambar.url)
        return "No Image"
    gambar_preview.short_description = 'Preview Gambar'
    
    def make_published(self, request, queryset):
        """Action untuk mengubah status berita menjadi published"""
        queryset.update(status='published', tanggal_publish=timezone.now())
        self.message_user(request, f"{queryset.count()} berita telah dipublikasikan.")
    make_published.short_description = "Publikasikan berita terpilih"
    
    def make_draft(self, request, queryset):
        """Action untuk mengubah status berita menjadi draft"""
        queryset.update(status='draft')
        self.message_user(request, f"{queryset.count()} berita diubah menjadi draft.")
    make_draft.short_description = "Ubah ke draft"
    
    def get_queryset(self, request):
        """Override queryset untuk menampilkan semua berita"""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(penulis=request.user)
    
    def save_model(self, request, obj, form, change):
        """Otomatis set penulis ke user yang sedang login saat membuat berita baru"""
        if not change:  # Jika ini adalah objek baru
            obj.penulis = request.user
        obj.save()