from .models import Category

def categories_processor(request):
    return {
        'categories': Category.objects.all()
    }

def user_display_name(request):
    user = request.user
    if user.is_authenticated:
        # Intentar obtener el nombre de la cuenta social (Google)
        social_account = user.socialaccount_set.all().first()
        if social_account:
            # Google pone el nombre completo en extra_data['name']
            name = social_account.extra_data.get('name')
            if name:
                return {'auth_display_name': name}
        
        # Si no es cuenta social o no hay nombre en extra_data, usar el username
        return {'auth_display_name': user.username}
    return {'auth_display_name': 'Usuario'}