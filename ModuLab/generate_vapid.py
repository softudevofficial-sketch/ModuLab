import os
from pywebpush import generate_vapid_keypair

vapid_keys = generate_vapid_keypair()

print("VAPID_PUBLIC_KEY =", vapid_keys['public_key'])
print("VAPID_PRIVATE_KEY =", vapid_keys['private_key'])
print("VAPID_ADMIN_EMAIL = 'admin@example.com'")
