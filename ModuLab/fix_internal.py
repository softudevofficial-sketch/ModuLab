with open('orders/views.py', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace("return redirect('custom_admin_categories')", "return redirect('/admin-productos/?tab=categories')")
text = text.replace("return redirect('custom_admin_subcategories')", "return redirect('/admin-productos/?tab=subcategories')")

with open('orders/views.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Fixed internal redirects")
