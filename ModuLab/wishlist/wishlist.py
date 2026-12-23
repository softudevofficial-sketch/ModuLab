from django.conf import settings
from shop.models import Product


class Wishlist:
    def __init__(self, request):
        """
        Inicializa la lista de favoritos.
        - Para usuarios autenticados: utiliza la base de datos (UserWishlist) para que
          los favoritos se sincronicen entre dispositivos (PC, móvil, etc.) con la misma cuenta.
        - Para usuarios anónimos: utiliza la sesión del navegador.
        """
        self.request = request
        self.session = request.session
        self.user = request.user if request.user.is_authenticated else None

        if self.user:
            self._init_db_wishlist()
        else:
            self._init_session_wishlist()

    def _init_db_wishlist(self):
        """Carga los favoritos de la base de datos para el usuario autenticado."""
        from .models import UserWishlist
        # Si había favoritos guardados en la sesión antes de este cambio, fusionarlos automáticamente
        session_wishlist = self.session.get(settings.WISHLIST_SESSION_ID)
        if session_wishlist:
            Wishlist.merge_session_wishlist_into_db(self.request, session_wishlist)

        pids = list(
            UserWishlist.objects.filter(user=self.user)
            .values_list('product_id', flat=True)
        )
        self.wishlist = [str(pid) for pid in pids]

    def _init_session_wishlist(self):
        """Carga los favoritos de la sesión para usuarios anónimos."""
        wishlist = self.session.get(settings.WISHLIST_SESSION_ID)
        if not wishlist:
            wishlist = self.session[settings.WISHLIST_SESSION_ID] = []
        self.wishlist = [str(pid) for pid in wishlist]

    def add(self, product):
        """Añade un producto a favoritos."""
        product_id_str = str(product.id)
        if product_id_str not in self.wishlist:
            self.wishlist.append(product_id_str)

        if self.user:
            from .models import UserWishlist
            UserWishlist.objects.get_or_create(user=self.user, product=product)
        else:
            self.save()

    def remove(self, product):
        """Elimina un producto de favoritos."""
        product_id_str = str(product.id)
        if product_id_str in self.wishlist:
            self.wishlist.remove(product_id_str)

        if self.user:
            from .models import UserWishlist
            UserWishlist.objects.filter(user=self.user, product=product).delete()
        else:
            self.save()

    def save(self):
        """Guarda la lista en la sesión para usuarios anónimos."""
        self.session[settings.WISHLIST_SESSION_ID] = self.wishlist
        self.session.modified = True

    def __iter__(self):
        """Itera sobre los productos de la lista."""
        product_ids = [int(pid) for pid in self.wishlist if pid.isdigit()]
        products = Product.objects.filter(id__in=product_ids)
        for product in products:
            yield product

    def __len__(self):
        return len(self.wishlist)

    def clear(self):
        """Limpia todos los favoritos."""
        if self.user:
            from .models import UserWishlist
            UserWishlist.objects.filter(user=self.user).delete()
        else:
            self.session.pop(settings.WISHLIST_SESSION_ID, None)
            self.session.modified = True
        self.wishlist = []

    def has_product(self, product_id):
        return str(product_id) in self.wishlist

    @staticmethod
    def merge_session_wishlist_into_db(request, session_wishlist: list):
        """
        Al iniciar sesión, migra los favoritos que el usuario agregó de forma anónima
        a su lista persistente en base de datos.
        """
        if not session_wishlist or not request.user.is_authenticated:
            return

        from .models import UserWishlist
        for pid_str in session_wishlist:
            try:
                pid = int(pid_str)
                product = Product.objects.filter(id=pid).first()
                if product:
                    UserWishlist.objects.get_or_create(user=request.user, product=product)
            except (ValueError, TypeError):
                continue

        # Limpiar la lista de sesión una vez fusionada
        request.session.pop(settings.WISHLIST_SESSION_ID, None)
        request.session.modified = True
