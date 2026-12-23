from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Count, Min, Max, Q
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from decimal import Decimal, InvalidOperation
from .models import Category, SubCategory, Product, HomeBanner
from cart.forms import CartAddProductForm
from cart.cart import Cart
from django.conf import settings
from django.http import JsonResponse
import json
import requests
from django.core.mail import send_mail
from django.contrib import messages
from .forms import ContactForm
from django.contrib.auth.decorators import login_required


def _parse_price(value):
    """Convierte un parámetro de precio a Decimal de forma segura."""
    if value in (None, ""):
        return None
    try:
        number = Decimal(str(value).strip().replace(",", "."))
    except (InvalidOperation, ValueError):
        return None
    if not number.is_finite() or number < 0:
        return None
    return number


def load_subcategories(request):
    category_id = request.GET.get('category_id')
    subcategories = SubCategory.objects.filter(category_id=category_id).order_by('name')
    return JsonResponse(list(subcategories.values('id', 'name')), safe=False)


def index(request):
    cart = Cart(request)
    categories = Category.objects.all()
    # Get 10 random products for the landing page carousel
    random_products = Product.objects.filter(available=True).order_by('?')[:10]
    banners = HomeBanner.objects.filter(active=True).order_by('order')
    return render(
        request,
        "shop/inicio.html",
        {
            "cart": cart, 
            "categories": categories,
            "random_products": random_products,
            "banners": banners
        },
    )


def product_list(request, category_slug=None):
    """Vista que lista los productos por categoría o todos."""
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)



        if category.slug == "natural-fit":
            random_fit_products = products.order_by('?')[:10]
            return render(
                request,
                "shop/NaturalFit.html",
                {
                    "category": category,
                    "categories": categories,
                    "products": products,
                    "random_products": random_fit_products,
                },
            )


        if category.slug == "desayunos-sorpresa":
            random_breakfast = products.order_by('?')[:10]
            return render(
                request,
                "shop/DesayunosSorpresas.html",
                {
                    "category": category,
                    "categories": categories,
                    "products": products,
                    "random_products": random_breakfast,
                },
            )
        
        if category.slug == "lociones-y-colonias":
            random_perfurms = products.order_by('?')[:10]
            return render(
                request,
                "shop/LocionesyColonias.html",
                {
                    "category": category,
                    "categories": categories,
                    "products": products,
                    "random_products": random_perfurms,
                },
            )

        if category.slug == "potenciadores-sexuales":
            random_boosters = products.order_by('?')[:10]
            return render(
                request,
                "shop/PotenciadoresSexuales.html",
                {
                    "category": category,
                    "categories": categories,
                    "products": products,
                    "random_products": random_boosters,
                },
            )   


    return render(
        request,
        "shop/product/list.html",
        {
            "category": category,
            "categories": categories,
            "products": products,
        },
    )


  
    return render(
        request,
        "shop/product/list.html",
        {
            "category": category,
            "categories": categories,
            "products": products,
        },
    )

def catalogo(request, category_slug=None):
    """Vista para mostrar el catálogo completo o filtrado por categoría con paginación."""
    category = None
    categories = Category.objects.annotate(
        total_products=Count('products', filter=Q(products__available=True))
    )
    products = Product.objects.filter(available=True)


    # Filtro por slug en URL (opcional, si se usa)
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    # Filtro por Checkboxes (parametro 'category' en GET)
    selected_categories_slugs = request.GET.getlist('category')
    if selected_categories_slugs:
        # Filtramos productos cuya categoría tenga el slug en la lista
        products = products.filter(category__slug__in=selected_categories_slugs)

    show_extra_filters = False
    brand_label = "Marca"
    
    target_slugs = ['natural-fit', 'lociones-y-colonias', 'desayunos-sorpresa']
    if (category and category.slug in target_slugs) or any(slug in selected_categories_slugs for slug in target_slugs):
        show_extra_filters = True

    brands = []
    product_types = []
    formats = []

    if show_extra_filters:
        # Get brands and types from products in the selected categories (ignoring other filters for the list options)
        # We create a separate queryset for extracting options to ensure we show all available options 
        # for the category, even if a specific brand is currently selected.
        options_products = Product.objects.filter(available=True)
        if category:
            options_products = options_products.filter(category=category)
        if selected_categories_slugs:
            options_products = options_products.filter(category__slug__in=selected_categories_slugs)
            
        brands = options_products.values_list('brand', flat=True).distinct().order_by('brand')
        # Filter out None or empty
        brands = [b for b in brands if b]
        
        product_types = SubCategory.objects.filter(products__in=options_products).distinct().order_by('name')
        
        formats = options_products.values_list('format', flat=True).distinct().order_by('format')
        formats = [f for f in formats if f]

    # Apply Brand Filter (Now uses name)
    selected_brands = request.GET.getlist('brand')
    if selected_brands:
        products = products.filter(brand__in=selected_brands)

    # Apply Format Filter
    selected_formats = request.GET.getlist('format')
    if selected_formats:
        products = products.filter(format__in=selected_formats)

    # Apply Product Type Filter
    selected_product_types = request.GET.getlist('product_type')
    if selected_product_types:
        products = products.filter(product_type__slug__in=selected_product_types)

    # Filtrado por Precio
    min_price_raw = (request.GET.get('min_price') or '').strip()
    max_price_raw = (request.GET.get('max_price') or '').strip()
    min_price_dec = _parse_price(min_price_raw)
    max_price_dec = _parse_price(max_price_raw)

    # Precios extremos para el slider/UI
    all_available = Product.objects.filter(available=True)
    price_range = all_available.aggregate(min=Min('price'), max=Max('price'))
    abs_min_price = int(price_range['min'] or 0)
    abs_max_price = int(price_range['max'] or 500000)

    if min_price_dec is not None:
        products = products.filter(price__gte=min_price_dec)
    if max_price_dec is not None:
        products = products.filter(price__lte=max_price_dec)

    min_price_val = min_price_raw if min_price_dec is not None else ''
    max_price_val = max_price_raw if max_price_dec is not None else ''

    # Orden seleccionado
    sort = request.GET.get("sort", "recommended")
    if sort == "price-asc":
        products = products.order_by("price", "name")
    elif sort == "price-desc":
        products = products.order_by("-price", "name")
    else:
        sort = "recommended"
        products = products.order_by("name")

    # Búsqueda por texto (nombre del producto)
    query = (request.GET.get("q") or "").strip() or None
    if query:
        products = products.filter(name__icontains=query)

    paginator = Paginator(products, 9)
    page = request.GET.get("page")
    try:
        products = paginator.page(page)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)

    active_filter_count = (
        len(selected_categories_slugs)
        + len(selected_brands)
        + len(selected_formats)
        + len(selected_product_types)
        + (1 if query else 0)
        + (1 if min_price_val or max_price_val else 0)
    )

    return render(
        request,
        "shop/catalogo.html",
        {
            "category": category,
            "categories": categories,
            "products": products,
            "page_obj": products,
            "is_paginated": products.has_other_pages(),
            "total_results": paginator.count,
            "active_categories": selected_categories_slugs,
            "query": query,
            "sort": sort,
            "brands": brands,
            "product_types": product_types,
            "active_brands": selected_brands,
            "active_product_types": selected_product_types,
            "show_extra_filters": show_extra_filters,
            "brand_label": brand_label,
            "formats": formats,
            "active_formats": selected_formats,
            "abs_min_price": abs_min_price,
            "abs_max_price": abs_max_price,
            "min_price": min_price_val,
            "max_price": max_price_val,
            "active_filter_count": active_filter_count,
        },
    )



def product_detail(request, id, slug):
    """Vista para detalle de un producto específico."""
    product = get_object_or_404(Product, id=id, slug=slug, available=True)
    cart_product_form = CartAddProductForm(max_quantity=product.stock)

    return render(
        request,
        "shop/product/detail.html",
        {
            "product": product,
            "cart_product_form": cart_product_form,
        },
    )

def product_search(request):
    """Vista para buscar productos en el catálogo."""
    query = (request.GET.get("q") or "").strip() or None
    category = None
    categories = Category.objects.annotate(
        total_products=Count('products', filter=Q(products__available=True))
    )
    products = Product.objects.filter(available=True)

    selected_categories_slugs = request.GET.getlist('category')
    if selected_categories_slugs:
        products = products.filter(category__slug__in=selected_categories_slugs)

    if query:
        products = products.filter(name__icontains=query)

    min_price_raw = (request.GET.get('min_price') or '').strip()
    max_price_raw = (request.GET.get('max_price') or '').strip()
    min_price_dec = _parse_price(min_price_raw)
    max_price_dec = _parse_price(max_price_raw)
    if min_price_dec is not None:
        products = products.filter(price__gte=min_price_dec)
    if max_price_dec is not None:
        products = products.filter(price__lte=max_price_dec)
    min_price_val = min_price_raw if min_price_dec is not None else ''
    max_price_val = max_price_raw if max_price_dec is not None else ''

    sort = request.GET.get("sort", "recommended")
    if sort == "price-asc":
        products = products.order_by("price", "name")
    elif sort == "price-desc":
        products = products.order_by("-price", "name")
    else:
        sort = "recommended"
        products = products.order_by("name")

    paginator = Paginator(products, 9)
    page = request.GET.get("page")
    try:
        products = paginator.page(page)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)

    price_range = Product.objects.filter(available=True).aggregate(min=Min('price'), max=Max('price'))

    active_filter_count = (
        len(selected_categories_slugs)
        + (1 if query else 0)
        + (1 if min_price_val or max_price_val else 0)
    )

    return render(
        request,
        "shop/catalogo.html",
        {
            "category": category,
            "categories": categories,
            "products": products,
            "page_obj": products,
            "is_paginated": products.has_other_pages(),
            "total_results": paginator.count,
            "active_categories": selected_categories_slugs,
            "query": query,
            "sort": sort,
            "brands": [],
            "product_types": [],
            "active_brands": [],
            "active_product_types": [],
            "show_extra_filters": False,
            "brand_label": "Marca",
            "formats": [],
            "active_formats": [],
            "abs_min_price": int(price_range['min'] or 0),
            "abs_max_price": int(price_range['max'] or 500000),
            "min_price": min_price_val,
            "max_price": max_price_val,
            "active_filter_count": active_filter_count,
        },
    )


def category_list(request):
    """Vista para listar todas las categorías disponibles."""
    categories = Category.objects.annotate(total_products=Count('products'))
    return render(request, "shop/category_list.html", {"categories": categories})


# ==========================
# 🤖 CHATBOT WHATSAPP GRATUITO
# ==========================

def whatsapp_webhook(request):
    """
    Webhook para recibir mensajes de WhatsApp desde el bot Node.js (whatsapp-web.js).
    Este endpoint recibe un JSON con el número y mensaje, y responde con texto dinámico.
    """
    if request.method == "POST":
        data = json.loads(request.body)
        numero = data.get("number")
        mensaje = data.get("message", "").lower()

        print(f"📩 Mensaje recibido de {numero}: {mensaje}")

        # Lógica de respuesta
        if "hola" in mensaje:
            respuesta = "👋 ¡Hola! Bienvenido a *Natural Fit Store*. ¿Deseas ver nuestros productos?"
        elif "catalogo" in mensaje or "productos" in mensaje:
            respuesta = "🛍️ Puedes visitar nuestro catálogo en:\nhttps://tusitio.com/catalogo"
        elif "contacto" in mensaje or "ayuda" in mensaje:
            respuesta = "📞 Contáctanos por este chat o visita https://tusitio.com/contacto"
        else:
            respuesta = "🤖 No entendí tu mensaje. Escribe *hola*, *catálogo* o *contacto*."

        # Enviar respuesta al bot Node.js (que reenviará por WhatsApp)
        try:
            requests.post("http://localhost:3000/send", json={
                "number": numero,
                "message": respuesta
            })
        except Exception as e:
            print("⚠️ Error al enviar mensaje:", e)

        return JsonResponse({"status": "ok", "reply": respuesta})

    return JsonResponse({"status": "invalid method"}, status=400)
@login_required
def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            email = form.cleaned_data['email']
            subject = form.cleaned_data['subject']
            message = form.cleaned_data['message']
            
            # Cuerpo del correo
            full_message = f"De: {name} <{email}>\n\nMensaje:\n{message}"
            
            try:
                send_mail(
                    f"Contacto MyShop: {subject}",
                    full_message,
                    settings.EMAIL_HOST_USER,
                    ['carabalijuan32@gmail.com'],
                    fail_silently=False,
                )
                return redirect('shop:contact')
            except Exception as e:
                pass
    else:
        form = ContactForm()
    
    return render(request, 'shop/contact.html', {'form': form})
