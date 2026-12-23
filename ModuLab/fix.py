with open('orders/views.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Fix indentations
text = text.replace("        log_activity('user', f'Usuario eliminado', 'bi-person-x')\n            return redirect", "        log_activity('user', f'Usuario eliminado', 'bi-person-x')\n        return redirect")
text = text.replace("        log_activity('product', f'Producto eliminado', 'bi-trash')\n            return redirect", "        log_activity('product', f'Producto eliminado', 'bi-trash')\n        return redirect")
text = text.replace("        log_activity('product', f'Categoría eliminada', 'bi-tags')\n            return redirect", "        log_activity('product', f'Categoría eliminada', 'bi-tags')\n        return redirect")
text = text.replace("        log_activity('product', f'Subcategoría eliminada', 'bi-diagram-2')\n            return redirect", "        log_activity('product', f'Subcategoría eliminada', 'bi-diagram-2')\n        return redirect")
text = text.replace("        log_activity('system', f'Cupón eliminado', 'bi-ticket')\n            return redirect", "        log_activity('system', f'Cupón eliminado', 'bi-ticket')\n        return redirect")
text = text.replace("        log_activity('order', f'Pedido eliminado', 'bi-bag-x')\n            return redirect", "        log_activity('order', f'Pedido eliminado', 'bi-bag-x')\n        return redirect")

with open('orders/views.py', 'w', encoding='utf-8') as f:
    f.write(text)
print('Indents fixed')
