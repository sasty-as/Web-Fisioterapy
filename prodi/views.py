from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from .models import Berita
from .forms import BeritaForm
from django.utils import timezone

# Helper function untuk cek apakah user adalah staff/admin
def is_staff_user(user):
    return user.is_staff or user.is_superuser

# ========== Halaman Utama ==========
def landing_page(request):
    latest_news = Berita.objects.filter(status='published').order_by('-tanggal_publish')[:6]
    context = {
        'latest_news': latest_news,
    }
    return render(request, 'prodi/landing_page.html', context)

def about(request):
    return render(request, 'prodi/about.html')

# ========== CRUD Berita ==========

# READ - List Berita
def berita_list(request):
    query = request.GET.get('q', '')
    tahun = request.GET.get('tahun', '')
    
    # Query dasar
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
    
    # Urutkan
    berita_list = berita_list.order_by('-tanggal_publish', '-created_at')
    
    # Ambil daftar tahun untuk filter
    tahun_list = Berita.objects.dates('tanggal_publish', 'year').distinct()
    tahun_list = [date.year for date in tahun_list]
    
    # Pagination
    paginator = Paginator(berita_list, 9)  # 9 berita per halaman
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
def berita_detail(request, id):
    berita = get_object_or_404(Berita, id=id)
    
    # User biasa hanya bisa melihat berita published
    if berita.status == 'draft' and not request.user.is_staff:
        messages.error(request, 'Anda tidak memiliki akses ke berita ini')
        return redirect('berita_list')
    
    # Berita terkait (berdasarkan tanggal)
    berita_terkait = Berita.objects.filter(
        status='published',
        tanggal_publish__date=berita.tanggal_publish.date()
    ).exclude(id=id)[:3]
    
    context = {
        'berita': berita,
        'berita_terkait': berita_terkait,
    }
    return render(request, 'prodi/berita_detail.html', context)

# CREATE - Tambah Berita
@login_required
@user_passes_test(is_staff_user, login_url='login')
def tambah_berita(request):
    if request.method == 'POST':
        form = BeritaForm(request.POST, request.FILES)
        if form.is_valid():
            berita = form.save(commit=False)
            berita.penulis = request.user
            
            # Jika status published, update tanggal publish
            if berita.status == 'published':
                berita.tanggal_publish = timezone.now()
            
            berita.save()
            
            messages.success(request, f'Berita "{berita.judul}" berhasil disimpan!')
            return redirect('berita_list')
    else:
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
    berita = get_object_or_404(Berita, id=id)
    
    # Hanya penulis atau superuser yang bisa edit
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
            return redirect('berita_detail', id=berita.id)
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
    berita = get_object_or_404(Berita, id=id)
    
    # Hanya penulis atau superuser yang bisa hapus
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