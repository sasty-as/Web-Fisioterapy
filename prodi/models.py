from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.urls import reverse

class Berita(models.Model):
    judul = models.CharField(
        max_length=200,
        verbose_name='Judul Berita'
    )
    
    isi_berita = models.TextField(
        verbose_name='Isi Berita',
        help_text='Tulis isi berita lengkap di sini'
    )
    
    tanggal_publish = models.DateTimeField(
        default=timezone.now,
        verbose_name='Tanggal Publikasi'
    )
    
    gambar = models.ImageField(
        upload_to='berita/images/',
        verbose_name='Gambar Berita',
        blank=True,
        null=True,
        help_text='Upload gambar untuk berita (opsional)'
    )
    
    penulis = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Penulis',
        related_name='berita_ditulis'
    )
    
    # Slug field untuk URL yang SEO-friendly
    slug = models.SlugField(
        max_length=255,
        unique=True,
        blank=True,
        verbose_name='Slug URL'
    )
    
    # Status publikasi
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
    ]
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='Status'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Berita'
        verbose_name_plural = 'Berita'
        ordering = ['-tanggal_publish', '-created_at']
    
    def __str__(self):
        return self.judul
    
    def save(self, *args, **kwargs):
        # Generate slug dari judul jika tidak ada
        if not self.slug:
            import re
            from django.utils.text import slugify
            self.slug = slugify(self.judul)
        
        # Jika ini adalah berita baru, set penulis ke user yang sedang login
        if not self.penulis and hasattr(self, '_current_user'):
            self.penulis = self._current_user
        
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return reverse('berita_detail', kwargs={'slug': self.slug})
    
    def ringkasan_berita(self, max_length=150):
        """Mengembalikan ringkasan berita untuk preview"""
        if len(self.isi_berita) > max_length:
            return self.isi_berita[:max_length] + '...'
        return self.isi_berita
    
    def published_recently(self):
        """Cek apakah berita dipublikasikan dalam 7 hari terakhir"""
        from django.utils import timezone
        return (timezone.now() - self.tanggal_publish).days <= 7