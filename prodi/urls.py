from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Halaman Utama
    path('', views.landing_page, name='landing_page'),
    path('about/', views.about, name='about'),
    
    # CRUD Berita
    path('berita/', views.berita_list, name='berita_list'),
    path('berita/<int:id>/', views.berita_detail, name='berita_detail'),
    path('berita/tambah/', views.tambah_berita, name='tambah_berita'),
    path('berita/<int:id>/edit/', views.edit_berita, name='edit_berita'),
    path('berita/<int:id>/hapus/', views.hapus_berita, name='hapus_berita'),
    
    # Authentication (sederhana)
    path('login/', auth_views.LoginView.as_view(
        template_name='prodi/login.html',
        redirect_authenticated_user=True
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='landing_page'), name='logout'),
]