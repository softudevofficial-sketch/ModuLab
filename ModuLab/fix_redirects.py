import re

path = r'c:\Proyecto Juan David\shop_jd - copia\myshop\orders\views.py'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

def fix_func(func_name, redirect_to):
    global text
    pattern = rf'(def {func_name}\(.*?\):.*?)(return redirect\([\'\"].*?[\'\"]\))'
    text = re.sub(pattern, rf'\g<1>return redirect(\'{redirect_to}\')', text, flags=re.DOTALL)

fix_func('custom_admin_product_create', 'custom_admin_products')
fix_func('custom_admin_product_edit', 'custom_admin_products')
fix_func('custom_admin_product_delete', 'custom_admin_products')

fix_func('custom_admin_category_create', 'custom_admin_categories')
fix_func('custom_admin_category_edit', 'custom_admin_categories')
fix_func('custom_admin_category_delete', 'custom_admin_categories')

fix_func('custom_admin_subcategory_create', 'custom_admin_subcategories')
fix_func('custom_admin_subcategory_edit', 'custom_admin_subcategories')
fix_func('custom_admin_subcategory_delete', 'custom_admin_subcategories')

with open(path, 'w', encoding='utf-8') as f:
    f.write(text)
print("Done")
