from shop.models import Profile, Product
from orders.models import ActivityLog, Order


def _nav_section(request):
    """Devuelve la sección activa del menú lateral del panel."""
    match = getattr(request, 'resolver_match', None)
    url_name = getattr(match, 'url_name', '') or ''

    if url_name == 'custom_admin_dashboard':
        return 'dashboard'
    if url_name.startswith('custom_admin_order') or url_name == 'admin_order_detail':
        return 'orders'
    if url_name in ('custom_admin_products', 'custom_admin_product_create',
                    'custom_admin_product_edit', 'custom_admin_product_delete'):
        tab = request.GET.get('tab', 'products')
        if url_name == 'custom_admin_products' and tab in ('categories', 'subcategories'):
            return tab
        return 'products'
    if url_name.startswith('custom_admin_category_'):
        return 'categories'
    if url_name.startswith('custom_admin_subcategory_'):
        return 'subcategories'
    if url_name.startswith('custom_admin_banner'):
        return 'banners'
    if url_name.startswith('custom_admin_user'):
        return 'users'
    if url_name in ('custom_admin_settings', 'custom_admin_password_change'):
        return 'settings'
    if url_name == 'custom_admin_search':
        return 'search'
    return ''


def admin_notifications(request):
    if request.path.startswith('/admin-') and request.user.is_staff:
        recent_activities = list(ActivityLog.objects.all()[:8])
        total_activity = ActivityLog.objects.count()

        # Get profile safely (create it if it does not exist yet)
        profile = getattr(request.user, 'profile', None)
        if not profile:
            profile, _ = Profile.objects.get_or_create(user=request.user)

        display_name = request.user.get_full_name().strip() or request.user.username

        return {
            'admin_notifications': recent_activities,
            'admin_notifications_count': total_activity,
            'user_profile': profile,
            'admin_nav_section': _nav_section(request),
            'admin_display_name': display_name,
            'admin_initials': ''.join(
                part[0].upper() for part in display_name.split()[:2] if part
            ) or request.user.username[:1].upper(),
            'nav_pending_orders': Order.objects.filter(paid=False).count(),
            'nav_low_stock': Product.objects.filter(stock__lte=3).count(),
        }
    return {}
