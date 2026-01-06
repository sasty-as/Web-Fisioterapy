from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Halaman Utama
    path('', views.landing_page, name='landing_page'),
    path('about/', views.about, name='about'),
    
    # Authentication
    path('login/', views.login_view, name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='landing_page'), name='logout'),
    
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # CRUD Berita
    path('berita/', views.berita_list, name='berita_list'),
    path('berita/<slug:slug>/', views.berita_detail, name='berita_detail'),
    path('berita/tambah/', views.tambah_berita, name='tambah_berita'),
    path('berita/<int:id>/edit/', views.edit_berita, name='edit_berita'),
    path('berita/<int:id>/hapus/', views.hapus_berita, name='hapus_berita'),
    
    # Utility
    path('berita/search/', views.berita_search, name='berita_search'),
    path('berita/tahun/<int:year>/', views.berita_by_year, name='berita_by_year'),
]

# Handler untuk error pages
handler404 = 'prodi.views.handler404'
handler500 = 'prodi.views.handler500'

# Untuk development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)