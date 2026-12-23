from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib.auth import get_user_model

class MySocialAccountAdapter(DefaultSocialAccountAdapter):
    def pre_social_login(self, request, sociallogin):
        """
        Invoked just after a user successfully authenticates via a social provider,
        but before the login is actually processed.
        
        We use this to automatically link the social account to an existing user
        if the email addresses match. This prevents the 'Email already taken' error
        and creates a seamless 'Login OR Register' experience.
        """
        
        # If the social account is already connected to a user, just let it pass (it's a login)
        if sociallogin.is_existing:
            return

        # Depending on the provider, the email might be in different places.
        # For Google, it is in extra_data.
        user_email = sociallogin.account.extra_data.get('email')

        # Ideally we only do this if the email is verified by the provider
        email_verified = sociallogin.account.extra_data.get('email_verified')

        if user_email and email_verified:
            User = get_user_model()
            try:
                # Check if a user with this email already exists
                existing_user = User.objects.get(email=user_email)
                
                # Connect this new social account to the existing user
                sociallogin.connect(request, existing_user)
                
            except User.DoesNotExist:
                # If user does not exist, let allauth handle the creation (Registration)
                pass
