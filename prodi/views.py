from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Berita
from .forms import BeritaForm
from django.utils import timezone
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import AuthenticationForm

# ========== HELPER FUNCTIONS ==========

def is_staff_user(user):
    """Helper function untuk cek apakah user adalah staff/admin"""
    return user.is_staff or user.is_superuser

# ========== Halaman Utama ==========

def landing_page(request):
    """
    Halaman utama website - menampilkan berita terbaru
    """
    latest_news = Berita.objects.filter(status='published').order_by('-tanggal_publish')[:6]
    
    context = {
        'latest_news': latest_news,
    }
    return render(request, 'prodi/landing_page.html', context)


def about(request):
    """
    Halaman about - informasi tentang program studi
    """
    return render(request, 'prodi/about.html')


# ========== Authentication Views ==========

def login_view(request):
    """
    View untuk login user
    """
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Login berhasil! Selamat datang {username}.')
                return redirect('berita_list')
        else:
            messages.error(request, 'Username atau password salah.')
    else:
        form = AuthenticationForm()
    
    return render(request, 'prodi/login.html', {'form': form})


# ========== CRUD Berita ==========

# READ - List Berita
def berita_list(request):
    """
    Menampilkan daftar berita dengan fitur pencarian, filter, dan pagination
    """
    # Ambil parameter dari GET request
    query = request.GET.get('q', '')
    tahun = request.GET.get('tahun', '')
    
    # Query dasar - ambil semua berita
    berita_list = Berita.objects.all()
    
    # Filter berdasarkan status (user biasa hanya lihat published)
    if not request.user.is_staff:
        berita_list = berita_list.filter(status='published')
    
    # Filter berdasarkan pencarian
    if query:
        berita_list = berita_list.filter(
            Q(judul__icontains=query) | 
            Q(isi_berita__icontains=query)
        )
    
    # Filter berdasarkan tahun
    if tahun:
        berita_list = berita_list.filter(tanggal_publish__year=tahun)
    
    # Urutkan dari yang terbaru
    berita_list = berita_list.order_by('-tanggal_publish', '-created_at')
    
    # Ambil daftar tahun unik untuk filter dropdown
    tahun_list = Berita.objects.dates('tanggal_publish', 'year').distinct()
    tahun_list = [date.year for date in tahun_list]
    
    # Pagination - 9 berita per halaman
    paginator = Paginator(berita_list, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'query': query,
        'tahun': tahun,
        'tahun_list': sorted(tahun_list, reverse=True),
    }
    return render(request, 'prodi/berita_list.html', context)


# READ - Detail Berita
def berita_detail(request, slug):
    """
    Menampilkan detail satu berita berdasarkan slug
    """
    berita = get_object_or_404(Berita, slug=slug)
    
    # Cek permission - user biasa hanya bisa melihat berita published
    if berita.status == 'draft' and not request.user.is_staff:
        messages.error(request, 'Anda tidak memiliki akses ke berita ini')
        return redirect('berita_list')
    
    # Ambil berita terkait (berdasarkan tanggal publish yang sama)
    berita_terkait = Berita.objects.filter(
        status='published',
        tanggal_publish__date=berita.tanggal_publish.date()
    ).exclude(slug=slug)[:3]
    
    context = {
        'berita': berita,
        'berita_terkait': berita_terkait,
    }
    return render(request, 'prodi/berita_detail.html', context)


# CREATE - Tambah Berita
@login_required
@user_passes_test(is_staff_user, login_url='login')
def tambah_berita(request):
    """
    View untuk menambah berita baru
    Hanya bisa diakses oleh staff/admin
    """
    if request.method == 'POST':
        form = BeritaForm(request.POST, request.FILES)
        if form.is_valid():
            berita = form.save(commit=False)
            berita.penulis = request.user
            
            # Jika status published, update tanggal publish ke sekarang
            if berita.status == 'published':
                berita.tanggal_publish = timezone.now()
            
            berita.save()  # Ini akan trigger save() method di model yang generate slug
            
            messages.success(request, f'Berita "{berita.judul}" berhasil disimpan!')
            return redirect('berita_detail', slug=berita.slug)
    else:
        # Form pertama kali dibuka, set default status draft
        form = BeritaForm(initial={'status': 'draft'})
    
    context = {
        'form': form,
        'title': 'Tambah Berita Baru',
        'submit_text': 'Simpan Berita',
    }
    return render(request, 'prodi/berita_form.html', context)


# UPDATE - Edit Berita
@login_required
@user_passes_test(is_staff_user, login_url='login')
def edit_berita(request, id):
    """
    View untuk mengedit berita yang sudah ada
    Hanya penulis atau superuser yang bisa edit
    """
    berita = get_object_or_404(Berita, id=id)
    
    # Cek permission - hanya penulis atau superuser yang bisa edit
    if berita.penulis != request.user and not request.user.is_superuser:
        messages.error(request, 'Anda tidak memiliki izin untuk mengedit berita ini')
        return redirect('berita_list')
    
    if request.method == 'POST':
        form = BeritaForm(request.POST, request.FILES, instance=berita)
        if form.is_valid():
            berita = form.save(commit=False)
            
            # Jika status berubah dari draft ke published
            if berita.status == 'published' and Berita.objects.get(id=id).status == 'draft':
                berita.tanggal_publish = timezone.now()
            
            berita.save()
            
            messages.success(request, f'Berita "{berita.judul}" berhasil diperbarui!')
            return redirect('berita_detail', slug=berita.slug)
    else:
        form = BeritaForm(instance=berita)
    
    context = {
        'form': form,
        'berita': berita,
        'title': 'Edit Berita',
        'submit_text': 'Update Berita',
    }
    return render(request, 'prodi/berita_form.html', context)


# DELETE - Hapus Berita
@login_required
@user_passes_test(is_staff_user, login_url='login')
def hapus_berita(request, id):
    """
    View untuk menghapus berita
    Hanya penulis atau superuser yang bisa hapus
    """
    berita = get_object_or_404(Berita, id=id)
    
    # Cek permission - hanya penulis atau superuser yang bisa hapus
    if berita.penulis != request.user and not request.user.is_superuser:
        messages.error(request, 'Anda tidak memiliki izin untuk menghapus berita ini')
        return redirect('berita_list')
    
    if request.method == 'POST':
        judul = berita.judul
        berita.delete()
        messages.success(request, f'Berita "{judul}" berhasil dihapus!')
        return redirect('berita_list')
    
    context = {
        'berita': berita,
    }
    return render(request, 'prodi/berita_confirm_delete.html', context)


# ========== Additional Utility Views ==========

def berita_search(request):
    """
    View khusus untuk pencarian berita (alternatif)
    """
    query = request.GET.get('q', '')
    
    if query:
        results = Berita.objects.filter(
            Q(judul__icontains=query) | 
            Q(isi_berita__icontains=query),
            status='published'
        ).order_by('-tanggal_publish')
    else:
        results = Berita.objects.none()
    
    context = {
        'results': results,
        'query': query,
        'count': results.count(),
    }
    
    return render(request, 'prodi/berita_search.html', context)


def berita_by_year(request, year):
    """
    View untuk menampilkan berita berdasarkan tahun
    """
    berita_list = Berita.objects.filter(
        tanggal_publish__year=year,
        status='published'
    ).order_by('-tanggal_publish')
    
    context = {
        'berita_list': berita_list,
        'year': year,
        'count': berita_list.count(),
    }
    
    return render(request, 'prodi/berita_year.html', context)


def handler404(request, exception):
    """
    Custom 404 error handler
    """
    return render(request, 'prodi/404.html', status=404)


def handler500(request):
    """
    Custom 500 error handler
    """
    return render(request, 'prodi/500.html', status=500)


# ========== Dashboard Views ==========

@login_required
def dashboard(request):
    """
    Dashboard untuk admin/staff
    """
    if not request.user.is_staff:
        messages.error(request, 'Anda tidak memiliki akses ke dashboard')
        return redirect('landing_page')
    
    # Hitung statistik
    total_berita = Berita.objects.count()
    published_berita = Berita.objects.filter(status='published').count()
    draft_berita = Berita.objects.filter(status='draft').count()
    berita_saya = Berita.objects.filter(penulis=request.user).count()
    
    # Berita terbaru yang dibuat oleh user ini
    berita_terbaru = Berita.objects.filter(penulis=request.user).order_by('-created_at')[:5]
    
    context = {
        'total_berita': total_berita,
        'published_berita': published_berita,
        'draft_berita': draft_berita,
        'berita_saya': berita_saya,
        'berita_terbaru': berita_terbaru,
    }
    
    return render(request, 'prodi/dashboard.html', context)