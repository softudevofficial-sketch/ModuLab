from django import forms


PRODUCT_QUANTITY_CHOICES = [(i, str(i)) for i in range(1, 21)]


class CartAddProductForm(forms.Form):
    quantity = forms.IntegerField(
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'quantity-input',
            'readonly': 'readonly',
            'style': 'display: none;'
        })
    )
    override = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.HiddenInput
    )

    def __init__(self, *args, **kwargs):
        max_quantity = kwargs.pop('max_quantity', 20)
        super(CartAddProductForm, self).__init__(*args, **kwargs)
        if max_quantity > 0:
            self.fields['quantity'].max_value = max_quantity
            self.fields['quantity'].widget.attrs['max'] = max_quantity
        else:
            self.fields['quantity'].max_value = 0
            self.fields['quantity'].initial = 0
            self.fields['quantity'].widget.attrs['max'] = 0
            self.fields['quantity'].widget.attrs['min'] = 0