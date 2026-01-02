from django import forms
from .models import Berita
from django.core.exceptions import ValidationError

class BeritaForm(forms.ModelForm):
    class Meta:
        model = Berita
        fields = ['judul', 'isi_berita', 'gambar', 'status']
        widgets = {
            'judul': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Masukkan judul berita'
            }),
            'isi_berita': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 10,
                'placeholder': 'Tulis isi berita di sini...'
            }),
            'gambar': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select'
            }),
        }
        labels = {
            'judul': 'Judul Berita',
            'isi_berita': 'Isi Berita',
            'gambar': 'Gambar Berita (Opsional)',
            'status': 'Status Publikasi',
        }
        help_texts = {
            'status': 'Pilih "Draft" untuk menyimpan sementara, "Published" untuk mempublikasikan',
        }
    
    def clean_judul(self):
        judul = self.cleaned_data.get('judul')
        if len(judul) < 10:
            raise ValidationError('Judul berita minimal 10 karakter')
        return judul
    
    def clean_isi_berita(self):
        isi_berita = self.cleaned_data.get('isi_berita')
        if len(isi_berita) < 50:
            raise ValidationError('Isi berita minimal 50 karakter')
        return isi_berita