from django import forms

from .models import Order, OrderItem, Pizza


class PizzaForm(forms.ModelForm):
    png_upload = forms.ImageField(
        label="Файл PNG",
        required=False,
        help_text="До 2 МБ. Для существующей карточки файл можно оставить без изменений.",
    )

    class Meta:
        model = Pizza
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["png_upload"].required = self.instance._state.adding

    def clean_png_upload(self):
        upload = self.cleaned_data["png_upload"]
        if upload:
            if upload.image.format != "PNG":
                raise forms.ValidationError("Загрузите изображение в формате PNG.")
            if upload.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Размер PNG должен быть не больше 2 МБ.")
        return upload

    def save(self, commit=True):
        upload = self.cleaned_data.get("png_upload")
        if upload:
            upload.seek(0)
            self.instance.image_png = upload.read()
        return super().save(commit=commit)


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = "__all__"

    def clean_customer(self):
        customer = self.cleaned_data["customer"]
        duplicate = Order.objects.filter(customer=customer, status=Order.Status.DRAFT).exclude(pk=self.instance.pk)
        if duplicate.exists():
            raise forms.ValidationError("У покупателя уже есть корзина. Откройте её в списке заказов.")
        return customer


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = "__all__"

    def clean(self):
        cleaned = super().clean()
        order = cleaned.get("order") or getattr(self.instance, "order", None)
        pizza = cleaned.get("pizza") or getattr(self.instance, "pizza", None)
        if order and order.status != Order.Status.DRAFT:
            raise forms.ValidationError("Состав можно редактировать только в корзине.")
        if pizza and not pizza.is_active:
            raise forms.ValidationError("Эта пицца сейчас недоступна.")
        return cleaned
