from decimal import Decimal

from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import Order, OrderItem, Pizza


class PizzaForm(forms.ModelForm):
    require_png_on_create = True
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
        self.fields["png_upload"].required = self.require_png_on_create and self.instance._state.adding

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


class CatalogPizzaForm(PizzaForm):
    require_png_on_create = False
    price_rubles = forms.DecimalField(
        label="Цена, ₽", min_value=Decimal("0.01"), max_digits=9, decimal_places=2, localize=True,
    )

    class Meta:
        model = Pizza
        fields = (
            "name", "category", "ingredients", "diameter_cm", "price_rubles",
            "png_upload", "image_alt", "is_active",
        )
        widgets = {"ingredients": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["price_rubles"] = self.instance.price_rubles
        self.fields["category"].queryset = self.fields["category"].queryset.order_by("name")
        self.fields["image_alt"].required = False
        self.fields["image_alt"].help_text = "Если поле пустое, описанием станет название пиццы."
        self.fields["png_upload"].help_text = "PNG до 2 МБ. Без файла используется текущее или демонстрационное фото."
        self.fields["png_upload"].widget.attrs["accept"] = "image/png"
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs["class"] = "form-check-input"
            elif isinstance(widget, forms.Select):
                widget.attrs["class"] = "form-select"
            else:
                widget.attrs["class"] = "form-control"
        self.fields["price_rubles"].widget.attrs["inputmode"] = "decimal"

    def clean(self):
        cleaned_data = super().clean()
        if "image_alt" in cleaned_data and not cleaned_data["image_alt"] and cleaned_data.get("name"):
            cleaned_data["image_alt"] = f"Пицца «{cleaned_data['name'][:240]}»"
        return cleaned_data

    def save(self, commit=True):
        self.instance.price_kopecks = int(self.cleaned_data["price_rubles"] * 100)
        return super().save(commit=commit)


class CatalogLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Логин"
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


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
