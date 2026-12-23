with open('orders/views.py', 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace("\\'", "'")

with open('orders/views.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Fixed backslashes")
