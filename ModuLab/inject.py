file_path = r'C:\Proyecto Juan David\shop_jd - copia\myvenv\Lib\site-packages\webpush\views.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

new_content = content.replace(
    'return HttpResponse(status=400)',
    'print(f"Forms Valid: Sub={subscription_form.is_valid()}, Web={web_push_form.is_valid()}"); print("Sub errors:", subscription_form.errors); print("Web errors:", web_push_form.errors); print("Auth:", request.user.is_authenticated); return HttpResponse(status=400)'
)
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(new_content)
