from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from shop.models import Product
from .wishlist import Wishlist
from django.http import JsonResponse

@require_POST
def wishlist_add(request, product_id):
    wishlist = Wishlist(request)
    product = get_object_or_404(Product, id=product_id)
    wishlist.add(product=product)
    return JsonResponse({'status': 'ok', 'total_items': len(wishlist)})

@require_POST
def wishlist_remove(request, product_id):
    wishlist = Wishlist(request)
    product = get_object_or_404(Product, id=product_id)
    wishlist.remove(product)
    return JsonResponse({'status': 'ok', 'total_items': len(wishlist)})

@require_POST
def wishlist_toggle(request, product_id):
    """Toggle wishlist item (add if not present, remove if present) via AJAX"""
    wishlist = Wishlist(request)
    product = get_object_or_404(Product, id=product_id)
    if wishlist.has_product(product_id):
        wishlist.remove(product)
        product.total_likes = max(0, product.total_likes - 1)
        product.save()
        action = 'removed'
    else:
        wishlist.add(product)
        product.total_likes += 1
        product.save()
        action = 'added'
        
    return JsonResponse({
        'status': 'ok', 
        'action': action, 
        'total_items': len(wishlist)
    })

def wishlist_detail(request):
    wishlist = Wishlist(request)
    products = list(wishlist) # Evaluate iterator to list
    
    # Get unique categories from products using a dictionary to preserve order based on first usage and uniqueness by ID
    categories = {}
    for product in products:
        if product.category.id not in categories:
            categories[product.category.id] = product.category
            
    return render(request, 'shop/Favoritos.html', {
        'wishlist': products, 
        'wishlist_categories': categories.values()
    })
