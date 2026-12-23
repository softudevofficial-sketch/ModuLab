from decimal import Decimal
from django.conf import settings
from shop.models import Product


class CartItem:
    def __init__(self, product, quantity=1):
        self.product = product
        self.quantity = quantity
        self.price = product.price


class Cart:
    def __init__(self, request):
        """
        Initialize the cart.
        - For authenticated users: uses the database (UserCart) so the cart
          persists across devices and browsers.
        - For anonymous users: falls back to the session-based cart.
        """
        self.request = request
        self.session = request.session
        self.user = request.user if request.user.is_authenticated else None

        if self.user:
            self._init_db_cart()
        else:
            self._init_session_cart()

    # ------------------------------------------------------------------
    # Initializers
    # ------------------------------------------------------------------

    def _init_db_cart(self):
        """Load (or create) the DB-backed cart for the authenticated user."""
        from .models import UserCart
        self._db_cart, _ = UserCart.objects.get_or_create(user=self.user)
        # Build an in-memory dict mirroring the session-cart format so that
        # the rest of the class can work uniformly.
        self.cart = {
            str(item.product_id): {
                'quantity': item.quantity,
                'price': str(item.price),
            }
            for item in self._db_cart.items.select_related('product')
        }

    def _init_session_cart(self):
        """Load (or create) the session-backed cart for anonymous users."""
        self._db_cart = None
        cart = self.session.get(settings.CART_SESSION_ID)
        if not cart:
            cart = self.session[settings.CART_SESSION_ID] = {}
        self.cart = cart

    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------

    def add(self, product, quantity=1, override_quantity=False):
        """
        Add a product to the cart or update its quantity.
        """
        product_id = str(product.id)
        if product_id not in self.cart:
            self.cart[product_id] = {'quantity': 0, 'price': str(product.price)}

        if override_quantity:
            self.cart[product_id]['quantity'] = quantity
        else:
            self.cart[product_id]['quantity'] += quantity

        self.save()

    def save(self):
        """Persist the cart to the appropriate storage backend."""
        if self.user:
            self._save_to_db()
        else:
            # Mark the session as modified so it gets written to storage.
            self.session.modified = True

    def _save_to_db(self):
        """Write the in-memory cart dict back to the database."""
        from .models import UserCartItem
        db_cart = self._db_cart

        # Determine which product IDs are in the cart now
        current_ids = set(int(pid) for pid in self.cart.keys())

        # Delete items that were removed
        db_cart.items.exclude(product_id__in=current_ids).delete()

        # Upsert remaining items
        for product_id_str, data in self.cart.items():
            product_id = int(product_id_str)
            UserCartItem.objects.update_or_create(
                cart=db_cart,
                product_id=product_id,
                defaults={
                    'quantity': data['quantity'],
                    'price': Decimal(data['price']),
                }
            )

    def remove(self, product):
        """
        Remove a product from the cart.
        """
        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def clear(self):
        """Remove the entire cart."""
        if self.user:
            self._db_cart.items.all().delete()
            self.cart = {}
        else:
            del self.session[settings.CART_SESSION_ID]
            self.session.modified = True

    # ------------------------------------------------------------------
    # Iteration & totals
    # ------------------------------------------------------------------

    def __iter__(self):
        """
        Iterate over the items in the cart and get the products
        from the database.
        """
        product_ids = self.cart.keys()
        products = Product.objects.filter(id__in=product_ids)

        cart = self.cart.copy()

        for product in products:
            current_item = cart[str(product.id)] = cart[str(product.id)].copy()
            current_item['product'] = product

        for item in cart.values():
            if 'product' not in item:
                item = item.copy()

            item['price'] = Decimal(item['price'])
            item['total_price'] = item['price'] * item['quantity']

            from django.contrib.humanize.templatetags.humanize import intcomma
            item['total_price_cop'] = f"${intcomma(int(item['total_price']))}"

            yield item

    def __len__(self):
        """Count all items in the cart."""
        return sum(item['quantity'] for item in self.cart.values())

    def get_total_price(self):
        return sum(Decimal(item['price']) * item['quantity'] for item in self.cart.values())

    def get_total_price_cop(self):
        from django.contrib.humanize.templatetags.humanize import intcomma
        return f"${intcomma(int(self.get_total_price()))}"

    # ------------------------------------------------------------------
    # Migration helper: session → DB (called after login)
    # ------------------------------------------------------------------

    @staticmethod
    def merge_session_cart_into_db(request, session_cart: dict):
        """
        After a user logs in, merge whatever was in their session cart into
        their persistent DB cart.  Items already in the DB cart have their
        quantities incremented (not overwritten) so no items are lost.
        """
        if not session_cart:
            return

        from .models import UserCart, UserCartItem

        db_cart, _ = UserCart.objects.get_or_create(user=request.user)

        product_ids = [int(pid) for pid in session_cart.keys()]
        products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}

        for product_id_str, data in session_cart.items():
            product_id = int(product_id_str)
            product = products.get(product_id)
            if not product:
                continue

            existing = db_cart.items.filter(product_id=product_id).first()
            if existing:
                existing.quantity += data['quantity']
                existing.save()
            else:
                UserCartItem.objects.create(
                    cart=db_cart,
                    product_id=product_id,
                    quantity=data['quantity'],
                    price=Decimal(data['price']),
                )

        # Clear the session cart now that it has been merged
        request.session.pop(settings.CART_SESSION_ID, None)
        request.session.modified = True