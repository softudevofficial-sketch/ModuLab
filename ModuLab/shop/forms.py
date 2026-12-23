from django import forms
from django.urls import reverse

from .models import Product, Category, SubCategory, HomeBanner


class ContactForm(forms.Form):
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={
        'class': 'form-control rounded-pill px-4 py-3',
        'placeholder': 'Tu nombre completo'
    }))
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'form-control rounded-pill px-4 py-3',
        'placeholder': 'Tu correo electrónico'
    }))
    subject = forms.CharField(max_length=200, widget=forms.TextInput(attrs={
        'class': 'form-control rounded-pill px-4 py-3',
        'placeholder': 'Asunto del mensaje'
    }))
    message = forms.CharField(widget=forms.Textarea(attrs={
        'class': 'form-control rounded-4 px-4 py-3',
        'placeholder': '¿En qué podemos ayudarte?',
        'rows': 5
    }))


class ProductAdminForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['category', 'product_type', 'name', 'slug', 'brand', 'model',
                  'format', 'image', 'description', 'price', 'stock', 'available']
        labels = {
            'category': 'Categoría',
            'product_type': 'Subcategoría',
            'name': 'Nombre del producto',
            'slug': 'Slug (URL amigable)',
            'brand': 'Marca',
            'model': 'Modelo / referencia',
            'format': 'Formato / presentación',
            'image': 'Imagen del producto',
            'description': 'Descripción',
            'price': 'Precio (COP)',
            'stock': 'Stock disponible',
            'available': 'Disponible en la tienda',
        }
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'Ej: Mesa antivibratoria premium',
                'autocomplete': 'off',
                'data-slug-source': 'true',
            }),
            'slug': forms.TextInput(attrs={
                'class': 'form-control',
                'readonly': 'readonly',
                'placeholder': 'Se genera automáticamente',
                'data-slug-target': 'true',
            }),
            'brand': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: ModuLab'}),
            'model': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: MA-200'}),
            'format': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 60 x 40 cm'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe las características principales del producto...',
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.01', 'min': '0', 'placeholder': '0',
            }),
            'stock': forms.NumberInput(attrs={
                'class': 'form-control', 'min': '0', 'placeholder': '0',
            }),
            'available': forms.CheckboxInput(attrs={'class': 'form-check-input', 'role': 'switch'}),
            'image': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
                'data-preview-input': 'true',
                'data-preview-box': '#productImagePreview',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].widget.attrs.update({
            'class': 'form-select',
            'data-subcategories-url': reverse('shop:ajax_load_subcategories'),
        })
        self.fields['product_type'].widget.attrs.update({'class': 'form-select'})
        self.fields['category'].empty_label = 'Selecciona una categoría'
        self.fields['product_type'].empty_label = 'Selecciona una subcategoría (opcional)'

        # Filtrar subcategorías si hay una categoría seleccionada (edición o POST)
        if 'category' in self.data:
            try:
                category_id = int(self.data.get('category'))
                self.fields['product_type'].queryset = SubCategory.objects.filter(
                    category_id=category_id).order_by('name')
            except (ValueError, TypeError):
                pass
        elif self.instance.pk and self.instance.category:
            self.fields['product_type'].queryset = self.instance.category.subcategories.all().order_by('name')
        else:
            self.fields['product_type'].queryset = SubCategory.objects.none()


class CategoryAdminForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'slug']
        labels = {
            'name': 'Nombre de la categoría',
            'slug': 'Slug (URL amigable)',
        }
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'Ej: Laboratorio',
                'autocomplete': 'off',
                'data-slug-source': 'true',
            }),
            'slug': forms.TextInput(attrs={
                'class': 'form-control',
                'readonly': 'readonly',
                'placeholder': 'Se genera automáticamente',
                'data-slug-target': 'true',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # El slug se genera automáticamente si se deja vacío.
        self.fields['slug'].required = False


class SubCategoryAdminForm(forms.ModelForm):
    class Meta:
        model = SubCategory
        fields = ['category', 'name', 'slug']
        labels = {
            'category': 'Categoría padre',
            'name': 'Nombre de la subcategoría',
            'slug': 'Slug (URL amigable)',
        }
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'Ej: Mesas antivibratorias',
                'autocomplete': 'off',
                'data-slug-source': 'true',
            }),
            'slug': forms.TextInput(attrs={
                'class': 'form-control',
                'readonly': 'readonly',
                'placeholder': 'Se genera automáticamente',
                'data-slug-target': 'true',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['slug'].required = False
        self.fields['category'].widget.attrs.update({'class': 'form-select'})
        self.fields['category'].empty_label = 'Selecciona una categoría'


class HomeBannerAdminForm(forms.ModelForm):
    class Meta:
        model = HomeBanner
        fields = ['title', 'image', 'order', 'active']
        labels = {
            'title': 'Título (opcional)',
            'image': 'Imagen del banner',
            'order': 'Orden de aparición',
            'active': 'Visible en la tienda',
        }
        help_texts = {
            'title': 'Texto alternativo que describe la imagen del banner.',
            'image': 'Formatos recomendados: JPG o PNG en formato horizontal (16:9).',
            'order': 'Los números menores aparecen primero en el carrusel de inicio.',
            'active': 'Si se desactiva, el banner dejará de mostrarse en la tienda.',
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'Ej: Nuevas mesas para laboratorio',
            }),
            'image': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',
                'data-preview-input': 'true',
                'data-preview-box': '#bannerImagePreview',
            }),
            'order': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'active': forms.CheckboxInput(attrs={'class': 'form-check-input', 'role': 'switch'}),
        }
