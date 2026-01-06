from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.urls import reverse
from django.utils.text import slugify
from django.core.exceptions import ValidationError

class Berita(models.Model):
    """
    Model untuk menyimpan data berita/artikel program studi
    """
    # Status publikasi
    STATUS_DRAFT = 'draft'
    STATUS_PUBLISHED = 'published'
    
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_PUBLISHED, 'Published'),
    ]
    
    # ========== FIELDS ==========
    
    # Judul berita (wajib)
    judul = models.CharField(
        max_length=200,
        verbose_name='Judul Berita',
        help_text='Masukkan judul berita (maksimal 200 karakter)',
        error_messages={
            'max_length': 'Judul tidak boleh lebih dari 200 karakter',
            'required': 'Judul berita wajib diisi'
        }
    )
    
    # Isi berita (wajib)
    isi_berita = models.TextField(
        verbose_name='Isi Berita',
        help_text='Tulis isi berita lengkap di sini',
        error_messages={
            'required': 'Isi berita wajib diisi'
        }
    )
    
    # Tanggal publish (otomatis)
    tanggal_publish = models.DateTimeField(
        default=timezone.now,
        verbose_name='Tanggal Publikasi',
        help_text='Tanggal ketika berita dipublikasikan'
    )
    
    # Gambar berita (opsional)
    gambar = models.ImageField(
        upload_to='berita/images/%Y/%m/%d/',  # Organize by date
        verbose_name='Gambar Berita',
        blank=True,
        null=True,
        help_text='Upload gambar untuk berita (format: JPG, PNG, GIF. Ukuran maks: 2MB)'
    )
    
    # Penulis (foreign key ke User)
    penulis = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Penulis',
        related_name='berita_ditulis',
        help_text='User yang menulis berita ini'
    )
    
    # Slug untuk URL yang SEO-friendly
    slug = models.SlugField(
        max_length=255,
        unique=True,
        blank=True,
        verbose_name='Slug URL',
        help_text='URL-friendly version of the title (auto-generated)',
        error_messages={
            'unique': 'Slug ini sudah digunakan. Judul mungkin terlalu mirip dengan berita lain'
        }
    )
    
    # Status publikasi
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT,
        verbose_name='Status Publikasi',
        help_text='Pilih status publikasi berita'
    )
    
    # Views counter (untuk statistik)
    views_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Jumlah Dilihat',
        help_text='Jumlah kali berita dilihat'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Dibuat Pada')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Diperbarui Pada')
    
    # ========== META OPTIONS ==========
    
    class Meta:
        verbose_name = 'Berita'
        verbose_name_plural = 'Berita'
        ordering = ['-tanggal_publish', '-created_at']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['status', 'tanggal_publish']),
            models.Index(fields=['penulis']),
        ]
    
    # ========== STRING REPRESENTATION ==========
    
    def __str__(self):
        return f"{self.judul[:50]}..." if len(self.judul) > 50 else self.judul
    
    # ========== CUSTOM METHODS ==========
    
    def save(self, *args, **kwargs):
        """
        Override save method untuk:
        1. Generate slug otomatis dari judul
        2. Handle slug duplikat
        3. Set tanggal publish jika status changed to published
        """
        
        # Generate slug dari judul jika tidak ada
        if not self.slug:
            self.slug = slugify(self.judul)
        
        # Handle slug duplikat
        original_slug = self.slug
        counter = 1
        
        # Cari slug unik
        while Berita.objects.filter(slug=self.slug).exclude(id=self.id).exists():
            self.slug = f"{original_slug}-{counter}"
            counter += 1
        
        # Jika status berubah dari draft ke published dan tanggal publish masih default
        if self.status == self.STATUS_PUBLISHED:
            # Cek apakah ini update atau create
            if self.pk:  # Jika objek sudah ada (update)
                try:
                    old_berita = Berita.objects.get(pk=self.pk)
                    if old_berita.status == self.STATUS_DRAFT:
                        self.tanggal_publish = timezone.now()
                except Berita.DoesNotExist:
                    pass
            else:  # Jika objek baru
                self.tanggal_publish = timezone.now()
        
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        """Mengembalikan URL absolut untuk detail berita"""
        return reverse('berita_detail', kwargs={'slug': self.slug})
    
    def get_admin_url(self):
        """Mengembalikan URL untuk admin edit"""
        return reverse('admin:prodi_berita_change', args=[self.id])
    
    def increment_views(self):
        """Menambah counter views"""
        self.views_count += 1
        self.save(update_fields=['views_count'])
    
    def ringkasan_berita(self, max_length=150):
        """Mengembalikan ringkasan berita untuk preview"""
        if len(self.isi_berita) > max_length:
            return self.isi_berita[:max_length] + '...'
        return self.isi_berita
    
    def published_recently(self):
        """Cek apakah berita dipublikasikan dalam 7 hari terakhir"""
        if self.status != self.STATUS_PUBLISHED:
            return False
        
        days_diff = (timezone.now() - self.tanggal_publish).days
        return days_diff <= 7
    
    def is_published(self):
        """Cek apakah berita sudah published"""
        return self.status == self.STATUS_PUBLISHED
    
    def waktu_lalu(self):
        """Mengembalikan string waktu yang lalu (e.g., '2 hari yang lalu')"""
        if not self.tanggal_publish:
            return ""
        
        now = timezone.now()
        diff = now - self.tanggal_publish
        
        if diff.days > 365:
            years = diff.days // 365
            return f"{years} tahun yang lalu"
        elif diff.days > 30:
            months = diff.days // 30
            return f"{months} bulan yang lalu"
        elif diff.days > 0:
            return f"{diff.days} hari yang lalu"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} jam yang lalu"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} menit yang lalu"
        else:
            return "Baru saja"
    
    # ========== VALIDATION METHODS ==========
    
    def clean(self):
        """Custom validation logic"""
        errors = {}
        
        # Validasi judul
        if len(self.judul) < 10:
            errors['judul'] = 'Judul harus minimal 10 karakter'
        
        # Validasi isi berita
        if len(self.isi_berita) < 50:
            errors['isi_berita'] = 'Isi berita harus minimal 50 karakter'
        
        # Validasi tanggal publish tidak boleh di masa depan jika published
        if self.status == self.STATUS_PUBLISHED and self.tanggal_publish > timezone.now():
            errors['tanggal_publish'] = 'Tanggal publikasi tidak boleh di masa depan'
        
        if errors:
            raise ValidationError(errors)
    
    # ========== PROPERTIES ==========
    
    @property
    def judul_pendek(self):
        """Property untuk judul yang dipotong"""
        return self.judul[:30] + '...' if len(self.judul) > 30 else self.judul
    
    @property
    def gambar_url(self):
        """Property untuk URL gambar"""
        if self.gambar and hasattr(self.gambar, 'url'):
            return self.gambar.url
        return None
    
    @property
    def penulis_nama(self):
        """Property untuk nama penulis"""
        return self.penulis.get_full_name() if self.penulis else "Anonymous"
    
    @property
    def penulis_username(self):
        """Property untuk username penulis"""
        return self.penulis.username if self.penulis else "admin"
    
    # ========== QUERY METHODS (classmethods) ==========
    
    @classmethod
    def get_published_news(cls):
        """Mengembalikan semua berita yang sudah published"""
        return cls.objects.filter(status=cls.STATUS_PUBLISHED)
    
    @classmethod
    def get_recent_news(cls, limit=5):
        """Mengembalikan berita terbaru yang sudah published"""
        return cls.objects.filter(
            status=cls.STATUS_PUBLISHED
        ).order_by('-tanggal_publish')[:limit]
    
    @classmethod
    def get_news_by_author(cls, author_id):
        """Mengembalikan berita berdasarkan penulis"""
        return cls.objects.filter(penulis_id=author_id).order_by('-tanggal_publish')
    
    @classmethod
    def get_news_by_year(cls, year):
        """Mengembalikan berita berdasarkan tahun"""
        return cls.objects.filter(
            status=cls.STATUS_PUBLISHED,
            tanggal_publish__year=year
        ).order_by('-tanggal_publish')
    
    @classmethod
    def search_news(cls, keyword):
        """Search berita berdasarkan keyword"""
        return cls.objects.filter(
            models.Q(judul__icontains=keyword) | 
            models.Q(isi_berita__icontains=keyword),
            status=cls.STATUS_PUBLISHED
        ).order_by('-tanggal_publish')


# ========== MODEL LAIN (Optional - untuk ekstensi) ==========

class KategoriBerita(models.Model):
    """
    Model untuk kategori berita (opsional, untuk ekstensi)
    """
    nama = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    deskripsi = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Kategori Berita'
        verbose_name_plural = 'Kategori Berita'
        ordering = ['nama']
    
    def __str__(self):
        return self.nama
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nama)
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return reverse('berita_by_category', kwargs={'slug': self.slug})


class KomentarBerita(models.Model):
    """
    Model untuk komentar berita (opsional, untuk ekstensi)
    """
    berita = models.ForeignKey(Berita, on_delete=models.CASCADE, related_name='komentar')
    nama = models.CharField(max_length=100)
    email = models.EmailField()
    isi_komentar = models.TextField()
    tanggal = models.DateTimeField(auto_now_add=True)
    disetujui = models.BooleanField(default=False)
    
    class Meta:
        verbose_name = 'Komentar'
        verbose_name_plural = 'Komentar'
        ordering = ['-tanggal']
    
    def __str__(self):
        return f"Komentar oleh {self.nama} pada {self.berita.judul[:30]}"
    
    def clean(self):
        # Validasi komentar
        if len(self.isi_komentar) < 10:
            raise ValidationError({'isi_komentar': 'Komentar harus minimal 10 karakter'})


class PengaturanSitus(models.Model):
    """
    Model untuk pengaturan situs (opsional)
    """
    nama_situs = models.CharField(max_length=200, default='Fisioterapi UMS')
    tagline = models.CharField(max_length=300, blank=True)
    logo = models.ImageField(upload_to='settings/', blank=True, null=True)
    favicon = models.ImageField(upload_to='settings/', blank=True, null=True)
    
    # Kontak
    alamat = models.TextField(blank=True)
    telepon = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    
    # Sosial Media
    facebook = models.URLField(blank=True)
    twitter = models.URLField(blank=True)
    instagram = models.URLField(blank=True)
    youtube = models.URLField(blank=True)
    
    # SEO
    meta_description = models.TextField(blank=True)
    meta_keywords = models.TextField(blank=True)
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Pengaturan Situs'
        verbose_name_plural = 'Pengaturan Situs'
    
    def __str__(self):
        return self.nama_situs
    
    def save(self, *args, **kwargs):
        # Hanya boleh ada satu instance
        self.__class__.objects.exclude(id=self.id).delete()
        super().save(*args, **kwargs)