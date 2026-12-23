from django.conf import settings

class DualSessionMiddleware:
    """
    Middleware that intercepts requests and responses to use different session cookies
    for the admin interface and the frontend. This allows a user to be logged into 
    both simultaneously with different accounts.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Use a different cookie name for admin vs frontend
        is_admin = request.path.startswith('/admin')
        real_cookie_name = 'admin_sessionid' if is_admin else 'frontend_sessionid'
        
        standard_name = settings.SESSION_COOKIE_NAME
        
        # Inject the correct cookie into request.COOKIES so SessionMiddleware uses it
        if real_cookie_name in request.COOKIES:
            request.COOKIES[standard_name] = request.COOKIES[real_cookie_name]
        elif standard_name in request.COOKIES:
            del request.COOKIES[standard_name]

        response = self.get_response(request)

        # Check if SessionMiddleware tried to set or delete the session cookie
        if standard_name in response.cookies:
            cookie = response.cookies[standard_name]
            
            # Copy all attributes to the real cookie
            kwargs = {}
            for key in ['max-age', 'expires', 'path', 'domain', 'secure', 'httponly', 'samesite']:
                if cookie[key]:
                    # Morsel keys have hyphens, kwargs have no hyphens or underscores for some.
                    # Django's set_cookie expects max_age, not max-age.
                    kwarg_key = key.replace('-', '_')
                    kwargs[kwarg_key] = cookie[key]
            
            response.set_cookie(real_cookie_name, value=cookie.value, **kwargs)
            
            # Remove the standard cookie so it doesn't pollute the browser
            del response.cookies[standard_name]

        return response
