from decimal import Decimal

from django.utils import timezone
from import_export import fields, resources, widgets

from .models import Order, Pizza


class ExcelTextWidget(widgets.CharWidget):
    def render(self, value, obj=None, **kwargs):
        text = super().render(value, obj, **kwargs)
        # A leading apostrophe keeps formula-like values as text in XLSX.
        return f"'{text}" if text.startswith("=") else text


class PizzaResource(resources.ModelResource):
    id = fields.Field(attribute="id", column_name="ID", widget=widgets.IntegerWidget(coerce_to_string=False))
    name = fields.Field(attribute="name", column_name="Пицца", widget=ExcelTextWidget())
    category = fields.Field(attribute="category__name", column_name="Категория", widget=ExcelTextWidget())
    diameter_cm = fields.Field(
        attribute="diameter_cm", column_name="Диаметр, см", widget=widgets.IntegerWidget(coerce_to_string=False),
    )
    price = fields.Field(column_name="Цена, ₽")
    availability = fields.Field(column_name="Есть в меню")

    class Meta:
        model = Pizza
        fields = ("id", "name", "category", "diameter_cm", "price", "availability")
        export_order = fields

    def filter_export(self, queryset, **kwargs):
        return queryset.select_related("category").defer("image_png")

    def dehydrate_price(self, pizza):
        return Decimal(pizza.price_kopecks) / 100

    def dehydrate_availability(self, pizza):
        return "Да" if pizza.is_active else "Нет"


class OrderResource(resources.ModelResource):
    id = fields.Field(
        attribute="id", column_name="Номер заказа", widget=widgets.IntegerWidget(coerce_to_string=False),
    )
    status = fields.Field(column_name="Статус")
    pickup_point = fields.Field(
        attribute="pickup_point__name", column_name="Точка самовывоза", widget=ExcelTextWidget(),
    )
    pickup_at = fields.Field(column_name="Время самовывоза (МСК)")
    placed_at = fields.Field(column_name="Время оформления (МСК)")
    total = fields.Field(column_name="Сумма, ₽")

    class Meta:
        model = Order
        fields = ("id", "status", "pickup_point", "pickup_at", "placed_at", "total")
        export_order = fields

    def filter_export(self, queryset, **kwargs):
        return queryset.with_total().select_related("pickup_point")

    def dehydrate_status(self, order):
        return order.get_status_display()

    def dehydrate_pickup_at(self, order):
        if order.pickup_at is not None:
            return timezone.localtime(order.pickup_at).replace(tzinfo=None)

    def dehydrate_placed_at(self, order):
        if order.placed_at is not None:
            return timezone.localtime(order.placed_at).replace(tzinfo=None)

    def dehydrate_total(self, order):
        return Decimal(order.total_kopecks) / 100
