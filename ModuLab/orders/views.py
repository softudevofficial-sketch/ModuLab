from django.shortcuts import render, redirect, get_object_or_404
from orders.models import ActivityLog
from webpush import send_user_notification
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.db.models import Q, Count, Sum

def log_activity(action_type, message, icon):
    ActivityLog.objects.create(action_type=action_type, message=message, icon=icon)
    
    # Notify staff users via Web Push
    payload = {
        "head": f"ModuLab - {action_type}",
        "body": message,
        "icon": "/static/img/favicon.ico",
        "url": "/admin-dashboard/"
    }
    
    from webpush.utils import send_notification_to_group
    try:
        send_notification_to_group("admin_staff", payload=payload, ttl=1000)
    except Exception as e:
        print(f"Error enviando push al grupo admin_staff: {e}")

from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from .models import OrderItem, Order
from django.db.models import Q
from .forms import OrderCreateForm
from .tasks import order_created
import weasyprint
from cart.cart import Cart
from django.http import HttpResponse
from django.urls import reverse
from django.template.loader import render_to_string
from django.contrib.staticfiles import finders

def order_create(request):
    cart = Cart(request)
    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            if request.user.is_authenticated:
                order.user = request.user
            order.save()
            for item in cart:
                product = item['product']
                OrderItem.objects.create(order=order,
                                         product=product,
                                         price=item['price'],
                                         quantity=item['quantity'])
                # Descontar stock
                product.stock -= item['quantity']
                product.save()
            # clear the cart
            cart.clear()

            # send email notification
            order_created(order.id)

            request.session['order_id'] = order.id
            return redirect(reverse('orders:order_created'))

    else:
        form = OrderCreateForm()
    return render(request,
                  'orders/order/create.html',
                  {'cart': cart, 'form': form})

def order_created_view(request):
    order_id = request.session.get('order_id')
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'orders/order/created.html', {'order': order})

@staff_member_required
def admin_order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request,
                  'admin_order_detail_view.html',
                  {'order': order})


@staff_member_required
def admin_order_pdf(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    html = render_to_string('orders/order/pdf.html',
                            {'order': order})
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'filename=order_{order.id}.pdf'
    weasyprint.HTML(string=html).write_pdf(response,
        stylesheets=[weasyprint.CSS(finders.find('css/pdf.css'))])
    return response

@login_required
def order_list(request):
    one_week_ago = timezone.now() - timedelta(days=7)
    orders = Order.objects.filter(user=request.user, created__gte=one_week_ago)
    return render(request, 'orders/order/list.html', {'orders': orders})

@login_required
def user_profile(request):
    all_orders = Order.objects.filter(user=request.user)
    
    one_week_ago = timezone.now() - timedelta(days=7)
    display_orders = all_orders.filter(created__gte=one_week_ago)
    
    last_order = all_orders.first()
    user_phone = last_order.postal_code if last_order else "No registrado"
    user_address = f"{last_order.address}, {last_order.city}" if last_order else "No registrada"
    
    total_orders = display_orders.count()
    active_orders = display_orders.filter(paid=False).count()
    total_spent = sum(order.get_total_cost() for order in display_orders)

    return render(request, 'orders/order/profile.html', {
        'orders': display_orders,
        'total_orders': total_orders,
        'active_orders': active_orders,
        'total_spent': total_spent,
        'user_address': user_address,
        'user_phone': user_phone,
    })

@staff_member_required
def custom_admin_dashboard(request):
    from django.contrib.auth import get_user_model
    from shop.models import Product
    User = get_user_model()
    
    # Calculate stats
    all_orders = Order.objects.all()
    
    paid_orders = all_orders.filter(paid=True)
    total_income = sum((order.get_total_cost() for order in paid_orders), 0)
    paid_orders_count = paid_orders.count()
    pending_orders_count = all_orders.filter(paid=False).count()
    total_orders_count = all_orders.count()
    average_order_value = (total_income / paid_orders_count) if paid_orders_count else 0

    total_customers = User.objects.filter(is_staff=False, is_superuser=False).count()
    staff_count = User.objects.filter(Q(is_staff=True) | Q(is_superuser=True)).count()

    recent_orders = all_orders.order_by('-created')[:6]

    # RANKINGS
    # 1. Los más pedidos (por cantidad total en ítems de pedido)
    top_requested = Product.objects.annotate(
        total_ordered=Sum('order_items__quantity')
    ).filter(total_ordered__gt=0).order_by('-total_ordered')[:5]

    # Inventario que requiere atención (stock bajo o agotado)
    inventory_alerts = Product.objects.filter(stock__lte=3).order_by('stock', 'name')[:5]
    inventory_alerts_count = Product.objects.filter(stock__lte=3).count()
    low_stock_count = Product.objects.filter(stock__gt=0, stock__lte=3).count()
    out_of_stock_count = Product.objects.filter(stock=0).count()
    products_count = Product.objects.count()
    
    return render(request, 'admin_dashboard.html', {
        'total_income': total_income,
        'average_order_value': average_order_value,
        'paid_orders_count': paid_orders_count,
        'pending_orders_count': pending_orders_count,
        'total_orders_count': total_orders_count,
        'total_customers': total_customers,
        'staff_count': staff_count,
        'recent_orders': recent_orders,
        'top_requested': top_requested,
        'inventory_alerts': inventory_alerts,
        'inventory_alerts_count': inventory_alerts_count,
        'low_stock_count': low_stock_count,
        'out_of_stock_count': out_of_stock_count,
        'products_count': products_count,
        'webpush': {'group': 'admin_staff'},
    })

@staff_member_required
def custom_admin_orders(request):
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
    
    q = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    if status not in ('paid', 'pending'):
        status = ''

    from django.db.models import Case, When, Value, IntegerField
    now = timezone.now()

    # Annotate with urgency level for sorting: Alta (0), Media (1), Baja (2)
    order_list = Order.objects.annotate(
        urgency_val=Case(
            When(paid=False, created__lt=now - timedelta(hours=48), then=Value(0)),
            When(paid=False, created__lt=now - timedelta(hours=24), then=Value(1)),
            default=Value(2),
            output_field=IntegerField(),
        )
    ).order_by('urgency_val', '-created')

    if q:
        clean_q = q.replace('#ORD-', '').replace('#', '').strip()
        query = Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q)
        if clean_q.isdigit():
            query |= Q(id=int(clean_q))
        order_list = order_list.filter(query)

    if status == 'paid':
        order_list = order_list.filter(paid=True)
    elif status == 'pending':
        order_list = order_list.filter(paid=False)

    priority = request.GET.get('priority', '')
    if priority not in ('alta', 'media', 'baja'):
        priority = ''
    if priority == 'alta':
        order_list = order_list.filter(urgency_val=0)
    elif priority == 'media':
        order_list = order_list.filter(urgency_val=1)
    elif priority == 'baja':
        order_list = order_list.filter(urgency_val=2)

    paginator = Paginator(order_list, 15)
    page = request.GET.get('page')

    try:
        orders = paginator.page(page)
    except PageNotAnInteger:
        orders = paginator.page(1)
    except EmptyPage:
        orders = paginator.page(paginator.num_pages)

    active_filter_count = sum(bool(v) for v in (q, status, priority))

    return render(request, 'admin_orders.html', {
        'orders': orders,
        'q': q,
        'status': status,
        'priority': priority,
        'active_filter_count': active_filter_count,
        'total_orders_count': Order.objects.count(),
        'total_filtered': paginator.count,
    })

@staff_member_required
def custom_admin_users(request):
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
    from django.contrib.auth import get_user_model
    User = get_user_model()

    q = request.GET.get('q', '').strip()
    role = request.GET.get('role', '')
    if role not in ('superuser', 'staff', 'customer'):
        role = ''
    state = request.GET.get('state', '')
    if state not in ('active', 'inactive'):
        state = ''

    user_list = User.objects.all().order_by('-date_joined')

    if q:
        user_list = user_list.filter(
            Q(username__icontains=q) |
            Q(email__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q)
        )

    if role == 'superuser':
        user_list = user_list.filter(is_superuser=True)
    elif role == 'staff':
        user_list = user_list.filter(is_staff=True, is_superuser=False)
    elif role == 'customer':
        user_list = user_list.filter(is_staff=False, is_superuser=False)

    if state == 'active':
        user_list = user_list.filter(is_active=True)
    elif state == 'inactive':
        user_list = user_list.filter(is_active=False)

    paginator = Paginator(user_list, 15)
    page = request.GET.get('page')

    try:
        users = paginator.page(page)
    except PageNotAnInteger:
        users = paginator.page(1)
    except EmptyPage:
        users = paginator.page(paginator.num_pages)

    active_filter_count = sum(bool(v) for v in (q, role, state))

    return render(request, 'admin_users.html', {
        'users': users,
        'q': q,
        'role': role,
        'state': state,
        'active_filter_count': active_filter_count,
        'total_users_count': User.objects.count(),
        'total_filtered': paginator.count,
    })

@staff_member_required
def custom_admin_user_create(request):
    from django.contrib.auth import get_user_model
    User = get_user_model()
    from .forms import UserAdminForm
    
    if request.method == 'POST':
        form = UserAdminForm(request.POST)
        if form.is_valid():
            # For create, password is required even though form has required=False.
            if not form.cleaned_data.get('password'):
                form.add_error('password', 'La contraseña es obligatoria para usuarios nuevos.')
            else:
                user = form.save()
                log_activity('user', f'Nuevo usuario creado: {user.username}', 'bi-person-plus')
                messages.success(request, f'Usuario «{user.username}» creado correctamente.')
                return redirect('custom_admin_users')
    else:
        form = UserAdminForm()
        
    return render(request, 'admin_user_form.html', {'form': form, 'title': 'Nuevo Usuario'})

@staff_member_required
def custom_admin_user_edit(request, user_id):
    from django.contrib.auth import get_user_model
    User = get_user_model()
    from .forms import UserAdminForm
    
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        form = UserAdminForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            log_activity('user', f'Usuario modificado: {user.username}', 'bi-person-gear')
            messages.success(request, f'Usuario «{user.username}» actualizado correctamente.')
            return redirect('custom_admin_users')
    else:
        form = UserAdminForm(instance=user)
        
    return render(request, 'admin_user_form.html', {'form': form, 'title': f'Editar Usuario: {user.username}', 'is_edit': True, 'user_obj': user})

@staff_member_required
def custom_admin_user_delete(request, user_id):
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    user = get_object_or_404(User, id=user_id)
    if user.id == request.user.id:
        messages.error(request, 'No puedes eliminar tu propia cuenta de administrador.')
        return redirect('custom_admin_users')
    if user.is_superuser:
        messages.error(request, 'Los superadministradores no se pueden eliminar desde el panel.')
        return redirect('custom_admin_users')
    if request.method == 'POST':
        username = user.username
        user.delete()
        log_activity('user', f'Usuario eliminado: {username}', 'bi-person-x')
        messages.success(request, f'Usuario «{username}» eliminado correctamente.')
        return redirect('custom_admin_users')
    return render(request, 'admin_user_confirm_delete.html', {'user_obj': user})

@staff_member_required
def custom_admin_products(request):
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
    from shop.models import Product, Category, SubCategory

    q = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    if not category_id.isdigit():
        category_id = ''
    available = request.GET.get('available', '')
    if available not in ('yes', 'no'):
        available = ''
    active_tab = request.GET.get('tab', 'products')
    if active_tab not in ('products', 'categories', 'subcategories'):
        active_tab = 'products'

    product_list = Product.objects.select_related('category', 'product_type').order_by('-created')

    if q:
        product_list = product_list.filter(
            Q(name__icontains=q) |
            Q(brand__icontains=q) |
            Q(model__icontains=q) |
            Q(slug__icontains=q)
        )
    if category_id:
        product_list = product_list.filter(category_id=int(category_id))
    if available == 'yes':
        product_list = product_list.filter(available=True)
    elif available == 'no':
        product_list = product_list.filter(available=False)

    paginator = Paginator(product_list, 15)
    page = request.GET.get('page')

    try:
        products = paginator.page(page)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)

    categories = Category.objects.annotate(
        products_count=Count('products', distinct=True),
        subcategories_count=Count('subcategories', distinct=True),
    ).order_by('name')
    subcategories = SubCategory.objects.select_related('category').annotate(
        products_count=Count('products', distinct=True)
    ).order_by('category__name', 'name')

    active_filter_count = sum(bool(v) for v in (q, category_id, available))

    return render(request, 'admin_products.html', {
        'products': products,
        'categories': categories,
        'subcategories': subcategories,
        'active_tab': active_tab,
        'q': q,
        'category_id': category_id,
        'available': available,
        'active_filter_count': active_filter_count,
        'products_total': Product.objects.count(),
        'categories_total': Category.objects.count(),
        'subcategories_total': SubCategory.objects.count(),
        'products_filtered': paginator.count,
    })

@staff_member_required
def custom_admin_product_create(request):
    from shop.models import Product
    from shop.forms import ProductAdminForm
    from django.utils.text import slugify
    
    if request.method == 'POST':
        form = ProductAdminForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            if not product.slug:
                product.slug = slugify(product.name)
            product.save()
            log_activity('product', f'Nuevo producto añadido: {product.name}', 'bi-box-seam')
            messages.success(request, f'Producto «{product.name}» creado correctamente.')
            return redirect('custom_admin_products')
    else:
        form = ProductAdminForm()
        
    existing_brands = Product.objects.values_list('brand', flat=True).distinct().order_by('brand')
    existing_brands = [b for b in existing_brands if b]

    return render(request, 'admin_product_form.html', {
        'form': form, 
        'title': 'Nuevo Producto',
        'existing_brands': existing_brands
    })

@staff_member_required
def custom_admin_product_edit(request, product_id):
    from shop.models import Product
    from shop.forms import ProductAdminForm
    from django.utils.text import slugify
    
    product = get_object_or_404(Product, id=product_id)
    if request.method == 'POST':
        form = ProductAdminForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            prod = form.save(commit=False)
            if not prod.slug:
                prod.slug = slugify(prod.name)
            prod.save()
            log_activity('product', f'Producto modificado: {prod.name}', 'bi-box-seam')
            messages.success(request, f'Producto «{prod.name}» actualizado correctamente.')
            return redirect('custom_admin_products')
    else:
        form = ProductAdminForm(instance=product)
        
    existing_brands = Product.objects.values_list('brand', flat=True).distinct().order_by('brand')
    existing_brands = [b for b in existing_brands if b]

    return render(request, 'admin_product_form.html', {
        'form': form, 
        'title': f'Editar Producto: {product.name}', 
        'is_edit': True, 
        'product_obj': product,
        'existing_brands': existing_brands
    })

@staff_member_required
def custom_admin_product_delete(request, product_id):
    from shop.models import Product
    
    product = get_object_or_404(Product, id=product_id)
    if request.method == 'POST':
        product_name = product.name
        product.delete()
        log_activity('product', f'Producto eliminado: {product_name}', 'bi-trash')
        messages.success(request, f'Producto «{product_name}» eliminado correctamente.')
        return redirect('custom_admin_products')
    return render(request, 'admin_product_confirm_delete.html', {'product_obj': product})

@staff_member_required
def custom_admin_category_create(request):
    from shop.forms import CategoryAdminForm
    from django.utils.text import slugify
    
    if request.method == 'POST':
        form = CategoryAdminForm(request.POST)
        if form.is_valid():
            cat = form.save(commit=False)
            if not cat.slug:
                cat.slug = slugify(cat.name)
            cat.save()
            log_activity('product', f'Nueva categoría creada: {cat.name}', 'bi-tags')
            messages.success(request, f'Categoría «{cat.name}» creada correctamente.')
            return redirect('/admin-productos/?tab=categories')
    else:
        form = CategoryAdminForm()
        
    return render(request, 'admin_category_form.html', {'form': form, 'title': 'Nueva Categoría', 'type': 'category'})

@staff_member_required
def custom_admin_category_edit(request, category_id):
    from shop.models import Category
    from shop.forms import CategoryAdminForm
    from django.utils.text import slugify
    
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        form = CategoryAdminForm(request.POST, instance=category)
        if form.is_valid():
            cat = form.save(commit=False)
            if not cat.slug:
                cat.slug = slugify(cat.name)
            cat.save()
            log_activity('product', f'Categoría modificada: {cat.name}', 'bi-tags')
            messages.success(request, f'Categoría «{cat.name}» actualizada correctamente.')
            return redirect('/admin-productos/?tab=categories')
    else:
        form = CategoryAdminForm(instance=category)
        
    return render(request, 'admin_category_form.html', {'form': form, 'title': f'Editar Categoría: {category.name}', 'type': 'category'})

@staff_member_required
def custom_admin_category_delete(request, category_id):
    from shop.models import Category
    
    category = get_object_or_404(Category, id=category_id)
    if request.method == 'POST':
        name = category.name
        category.delete()
        log_activity('product', f'Categoría eliminada: {name}', 'bi-tags')
        messages.success(request, f'Categoría «{name}» eliminada correctamente.')
        return redirect('/admin-productos/?tab=categories')
    return render(request, 'admin_category_confirm_delete.html', {
        'obj': category,
        'type': 'category',
        'products_count': category.products.count(),
        'subcategories_count': category.subcategories.count(),
    })

@staff_member_required
def custom_admin_subcategory_create(request):
    from shop.forms import SubCategoryAdminForm
    from django.utils.text import slugify
    
    if request.method == 'POST':
        form = SubCategoryAdminForm(request.POST)
        if form.is_valid():
            sub = form.save(commit=False)
            if not sub.slug:
                sub.slug = slugify(sub.name)
            sub.save()
            log_activity('product', f'Nueva subcategoría creada: {sub.name}', 'bi-diagram-2')
            messages.success(request, f'Subcategoría «{sub.name}» creada correctamente.')
            return redirect('/admin-productos/?tab=subcategories')
    else:
        form = SubCategoryAdminForm()
        
    return render(request, 'admin_category_form.html', {'form': form, 'title': 'Nueva Subcategoría', 'type': 'subcategory'})

@staff_member_required
def custom_admin_subcategory_edit(request, subcategory_id):
    from shop.models import SubCategory
    from shop.forms import SubCategoryAdminForm
    from django.utils.text import slugify
    
    subcategory = get_object_or_404(SubCategory, id=subcategory_id)
    if request.method == 'POST':
        form = SubCategoryAdminForm(request.POST, instance=subcategory)
        if form.is_valid():
            sub = form.save(commit=False)
            if not sub.slug:
                sub.slug = slugify(sub.name)
            sub.save()
            log_activity('product', f'Subcategoría modificada: {sub.name}', 'bi-diagram-2')
            messages.success(request, f'Subcategoría «{sub.name}» actualizada correctamente.')
            return redirect('/admin-productos/?tab=subcategories')
    else:
        form = SubCategoryAdminForm(instance=subcategory)
        
    return render(request, 'admin_category_form.html', {'form': form, 'title': f'Editar Subcategoría: {subcategory.name}', 'type': 'subcategory'})

@staff_member_required
def custom_admin_subcategory_delete(request, subcategory_id):
    from shop.models import SubCategory
    
    subcategory = get_object_or_404(SubCategory, id=subcategory_id)
    if request.method == 'POST':
        name = subcategory.name
        subcategory.delete()
        log_activity('product', f'Subcategoría eliminada: {name}', 'bi-diagram-2')
        messages.success(request, f'Subcategoría «{name}» eliminada correctamente.')
        return redirect('/admin-productos/?tab=subcategories')
    return render(request, 'admin_category_confirm_delete.html', {
        'obj': subcategory,
        'type': 'subcategory',
        'products_count': subcategory.products.count(),
    })

@staff_member_required
def custom_admin_search(request):
    q = request.GET.get('q', '').strip()

    from shop.models import Product, Category, SubCategory
    from django.contrib.auth import get_user_model
    User = get_user_model()

    context = {'q': q}

    if q:
        # Search Orders by ID, email or names (never compare integer columns with text)
        order_query = Q(first_name__icontains=q) | Q(last_name__icontains=q) | Q(email__icontains=q)
        order_digits = q.replace('#ORD-', '').replace('#', '').strip()
        if order_digits.isdigit():
            order_query |= Q(id=int(order_digits))
        orders = Order.objects.filter(order_query).order_by('-created')[:10]

        # Search Products by name, brand, model, slug or description
        products = Product.objects.filter(
            Q(name__icontains=q) |
            Q(brand__icontains=q) |
            Q(model__icontains=q) |
            Q(slug__icontains=q) |
            Q(description__icontains=q)
        ).select_related('category').order_by('name')[:10]

        # Search Users by username, email or names
        users = User.objects.filter(
            Q(username__icontains=q) |
            Q(email__icontains=q) |
            Q(first_name__icontains=q) |
            Q(last_name__icontains=q)
        ).order_by('-date_joined')[:10]

        # Search Categories & Subcategories
        categories = Category.objects.filter(
            Q(name__icontains=q) | Q(slug__icontains=q)
        ).order_by('name')[:5]
        subcategories = SubCategory.objects.filter(
            Q(name__icontains=q) | Q(slug__icontains=q)
        ).select_related('category').order_by('name')[:5]

        context.update({
            'orders': orders,
            'products': products,
            'users': users,
            'categories': categories,
            'subcategories': subcategories,
            'has_results': any([orders, products, users, categories, subcategories]),
            'total_found': sum(len(x) for x in (orders, products, users, categories, subcategories)),
        })
    else:
        context['has_results'] = False
        context['total_found'] = 0

    return render(request, 'admin_search_results.html', context)

@staff_member_required
def custom_admin_settings(request):
    from django.contrib.auth import get_user_model
    from django.contrib import messages
    from shop.models import Profile
    User = get_user_model()
    
    # Ensure profile exists
    profile, created = Profile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        # Update user profile
        user = request.user
        email = request.POST.get('email', '').strip()
        if not email:
            messages.error(request, 'El correo electrónico es obligatorio.')
            return redirect('custom_admin_settings')
        user.first_name = request.POST.get('first_name', '').strip()
        user.last_name = request.POST.get('last_name', '').strip()
        user.email = email
        user.save()
        
        # Handle profile image
        if 'image' in request.FILES:
            profile.image = request.FILES['image']
            profile.save()
            
        log_activity('system', 'Perfil de administrador actualizado', 'bi-person-badge')
        messages.success(request, 'Perfil actualizado correctamente.')
        return redirect('custom_admin_settings')
        
    return render(request, 'admin_settings.html', {
        'user': request.user,
        'profile': profile
    })

@staff_member_required
def custom_admin_order_create(request):
    from .forms import OrderAdminForm
    
    if request.method == 'POST':
        form = OrderAdminForm(request.POST)
        if form.is_valid():
            order = form.save()
            log_activity('order', f'Nuevo pedido creado manualmente: #ORD-{order.id}', 'bi-bag-plus')
            messages.success(request, f'Pedido #ORD-{order.id} creado correctamente.')
            return redirect('custom_admin_orders')
    else:
        form = OrderAdminForm()
        
    return render(request, 'admin_order_form.html', {'form': form, 'title': 'Nuevo Pedido'})

@staff_member_required
def custom_admin_order_edit(request, order_id):
    from .models import Order
    from .forms import OrderAdminForm
    
    order = get_object_or_404(Order, id=order_id)
    if request.method == 'POST':
        form = OrderAdminForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            log_activity('order', f'Pedido modificado: #ORD-{order.id}', 'bi-bag-check')
            messages.success(request, f'Pedido #ORD-{order.id} actualizado correctamente.')
            return redirect('custom_admin_orders')
    else:
        form = OrderAdminForm(instance=order)
        
    return render(request, 'admin_order_form.html', {'form': form, 'title': f'Editar Pedido #ORD-{order.id}', 'is_edit': True, 'order_obj': order})

@staff_member_required
def custom_admin_order_delete(request, order_id):
    from .models import Order
    
    order = get_object_or_404(Order, id=order_id)
    if request.method == 'POST':
        order_id_ref = order.id
        order.delete()
        log_activity('order', f'Pedido eliminado: #ORD-{order_id_ref}', 'bi-bag-x')
        messages.success(request, f'Pedido #ORD-{order_id_ref} eliminado correctamente.')
        return redirect('custom_admin_orders')
    return render(request, 'admin_order_confirm_delete.html', {
        'order_obj': order,
        'items_count': order.items.count(),
        'items_total': order.get_total_cost(),
    })

from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages

@staff_member_required
def custom_admin_password_change(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # Important to keep user logged in
            messages.success(request, 'Tu contraseña ha sido actualizada exitosamente.')
            return redirect('custom_admin_settings')
        else:
            messages.error(request, 'No se pudo actualizar la contraseña. Por favor verifica que cumpla con los requisitos.')
    else:
        form = PasswordChangeForm(request.user)
        
    for field in form.fields.values():
        field.widget.attrs['class'] = 'form-control'
        field.widget.attrs['autocomplete'] = 'new-password'
    return render(request, 'admin_password_change.html', {'form': form})

@staff_member_required
def custom_admin_clear_notifications(request):
    from django.http import JsonResponse
    if request.method != 'POST':
        return redirect('custom_admin_dashboard')
    ActivityLog.objects.all().delete()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'remaining': 0})

    return redirect(request.META.get('HTTP_REFERER', 'custom_admin_dashboard'))

@staff_member_required
def custom_admin_delete_notification(request, log_id):
    from django.http import JsonResponse
    if request.method != 'POST':
        return redirect('custom_admin_dashboard')
    log = get_object_or_404(ActivityLog, id=log_id)
    log.delete()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'remaining': ActivityLog.objects.count()})

    return redirect(request.META.get('HTTP_REFERER', 'custom_admin_dashboard'))

@staff_member_required
def custom_admin_banners(request):
    from shop.models import HomeBanner
    banners = HomeBanner.objects.all().order_by('order', 'id')
    return render(request, 'admin_banners.html', {'banners': banners})

@staff_member_required
def custom_admin_banner_create(request):
    from shop.forms import HomeBannerAdminForm
    if request.method == 'POST':
        form = HomeBannerAdminForm(request.POST, request.FILES)
        if form.is_valid():
            banner = form.save()
            log_activity('system', f'Nuevo banner agregado: {banner}', 'bi-image')
            messages.success(request, 'Banner creado correctamente.')
            return redirect('custom_admin_banners')
    else:
        form = HomeBannerAdminForm()
    return render(request, 'admin_banner_form.html', {'form': form, 'title': 'Nuevo Banner'})

@staff_member_required
def custom_admin_banner_edit(request, banner_id):
    from shop.models import HomeBanner
    from shop.forms import HomeBannerAdminForm
    banner = get_object_or_404(HomeBanner, id=banner_id)
    if request.method == 'POST':
        form = HomeBannerAdminForm(request.POST, request.FILES, instance=banner)
        if form.is_valid():
            form.save()
            log_activity('system', f'Banner modificado: {banner}', 'bi-image')
            messages.success(request, 'Banner actualizado correctamente.')
            return redirect('custom_admin_banners')
    else:
        form = HomeBannerAdminForm(instance=banner)
    return render(request, 'admin_banner_form.html', {'form': form, 'title': 'Editar Banner'})

@staff_member_required
def custom_admin_banner_delete(request, banner_id):
    from shop.models import HomeBanner
    banner = get_object_or_404(HomeBanner, id=banner_id)
    if request.method == 'POST':
        label = str(banner)
        banner.delete()
        log_activity('system', f'Banner eliminado: {label}', 'bi-image')
        messages.success(request, 'Banner eliminado correctamente.')
        return redirect('custom_admin_banners')
    return render(request, 'admin_banner_confirm_delete.html', {'banner': banner})