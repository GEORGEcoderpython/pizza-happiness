import base64
from decimal import Decimal

from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.html import format_html
from django.views.decorators.http import require_safe
from import_export.admin import ExportMixin
from import_export.formats.base_formats import XLSX
from import_export.forms import ExportForm
from simple_history.admin import SimpleHistoryAdmin

from .forms import OrderForm, OrderItemForm, PizzaForm
from .models import Category, Order, OrderItem, PickupPoint, Pizza, Profile
from .resources import OrderResource, PizzaResource


admin.site.site_header = "Пицца счастья"
admin.site.site_title = "Пицца счастья"
admin.site.index_title = "Управление пиццерией"
admin.site.empty_value_display = "—"

AUDIT_FIELDS = ("created_at", "created_by", "updated_at", "updated_by")
ITEM_AUDIT_FIELDS = (
    "pizza_name", "diameter_cm", "unit_price_kopecks", "added_at", "added_by", "updated_at", "updated_by",
)


def audit_actor(request):
    actor = Profile.objects.filter(phone=request.user.get_username(), role=Profile.Role.ADMIN).first()
    if actor is None:
        raise PermissionDenied("Для записи требуется профиль администратора с телефоном, совпадающим с логином.")
    return actor


def rubles(kopecks):
    return f"{Decimal(kopecks) / 100:.2f} ₽".replace(".", ",")


def save_item(item, actor):
    if item._state.adding:
        item.added_by = actor
    item.pizza_name = item.pizza.name
    item.diameter_cm = item.pizza.diameter_cm
    item.unit_price_kopecks = item.pizza.price_kopecks
    item.updated_at = timezone.now()
    item.updated_by = actor
    item.save()


def touch_cart(cart_id, actor):
    # Изменение позиции обновляет метки корзины без новой версии самого заказа.
    Order.objects.filter(pk=cart_id, status=Order.Status.DRAFT).update(
        updated_at=timezone.now(), updated_by=actor,
    )


class AuditedAdmin(admin.ModelAdmin):
    readonly_fields = AUDIT_FIELDS
    date_hierarchy = "created_at"
    ordering = ("-created_at",)

    def save_model(self, request, obj, form, change):
        actor = audit_actor(request)
        if not change:
            obj.created_by = actor
        obj.updated_by = actor
        obj.updated_at = timezone.now()
        super().save_model(request, obj, form, change)

    def delete_model(self, request, obj):
        audit_actor(request)
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        audit_actor(request)
        super().delete_queryset(request, queryset)


@admin.register(Profile)
class ProfileAdmin(AuditedAdmin):
    list_display = ("id", "name", "phone", "role", "orders_count", "created_at")
    list_display_links = ("id", "name")
    list_filter = ("role", "created_at")
    search_fields = ("name", "phone")
    readonly_fields = ("created_at", "updated_at", "updated_by")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(order_count=Count("orders"))

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return (*self.readonly_fields, "role", "phone")
        return self.readonly_fields

    def save_model(self, request, obj, form, change):
        obj.updated_by = audit_actor(request)
        obj.updated_at = timezone.now()
        obj.save()

    @admin.display(description="Заказы", ordering="order_count")
    def orders_count(self, obj):
        return obj.order_count


class CategoryPizzaInline(admin.TabularInline):
    model = Pizza
    fields = ("name", "diameter_cm", "price_kopecks", "is_active")
    readonly_fields = fields
    show_change_link = True
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Category)
class CategoryAdmin(AuditedAdmin):
    list_display = ("id", "name", "pizzas_count", "created_at")
    list_display_links = ("id", "name")
    list_filter = ("created_at",)
    search_fields = ("name",)
    inlines = (CategoryPizzaInline,)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(pizza_count=Count("pizzas"))

    @admin.display(description="Пицц в категории", ordering="pizza_count")
    def pizzas_count(self, obj):
        return obj.pizza_count


@admin.register(PickupPoint)
class PickupPointAdmin(AuditedAdmin):
    list_display = ("id", "name", "address", "opening_hours", "is_active", "orders_count")
    list_display_links = ("id", "name")
    list_filter = ("is_active", "created_at")
    search_fields = ("name", "address")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(order_count=Count("orders"))

    @admin.display(description="Заказы", ordering="order_count")
    def orders_count(self, obj):
        return obj.order_count


class HistoricalExcelAdmin(ExportMixin, SimpleHistoryAdmin):
    formats = (XLSX,)
    export_form_class = ExportForm

    @method_decorator(require_safe)
    def history_form_view(self, request, object_id, version_id, extra_context=None):
        return super().history_form_view(request, object_id, version_id, extra_context)


@admin.register(Pizza)
class PizzaAdmin(HistoricalExcelAdmin, AuditedAdmin):
    form = PizzaForm
    resource_classes = (PizzaResource,)
    history_list_display = ("price_kopecks", "is_active")
    list_display = ("id", "name", "category", "diameter_cm", "price_rubles", "is_active")
    list_display_links = ("id", "name")
    list_filter = ("is_active", "category", "diameter_cm")
    list_select_related = ("category",)
    search_fields = ("name", "ingredients", "category__name")
    raw_id_fields = ("category",)
    readonly_fields = (*AUDIT_FIELDS, "image_preview")
    fieldsets = (
        (None, {"fields": ("name", "category", "diameter_cm", "ingredients", "price_kopecks", "is_active")}),
        ("Изображение", {"fields": ("png_upload", "image_alt", "image_preview")}),
        ("История", {"fields": AUDIT_FIELDS}),
    )

    def price_rubles(self, obj):
        return rubles(obj.price_kopecks)

    price_rubles.short_description = "Цена, ₽"
    price_rubles.admin_order_field = "price_kopecks"

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Текущее изображение")
    def image_preview(self, obj):
        if obj is None or not obj.image_png:
            return None
        encoded = base64.b64encode(obj.image_png).decode("ascii")
        return format_html(
            '<img src="data:image/png;base64,{}" width="160" height="160" style="object-fit:contain" alt="{}">',
            encoded, obj.image_alt,
        )


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    form = OrderItemForm
    fields = ("pizza", "quantity", "unit_price_kopecks", "added_at")
    readonly_fields = ("unit_price_kopecks", "added_at")
    raw_id_fields = ("pizza",)
    extra = 1
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return (obj is None or obj.status == Order.Status.DRAFT) and super().has_add_permission(request, obj)

    def has_change_permission(self, request, obj=None):
        return (obj is None or obj.status == Order.Status.DRAFT) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return (obj is None or obj.status == Order.Status.DRAFT) and super().has_delete_permission(request, obj)


@admin.register(Order)
class OrderAdmin(HistoricalExcelAdmin):
    form = OrderForm
    resource_classes = (OrderResource,)
    history_list_display = ("status", "pickup_at")
    list_display = ("order_number", "customer", "pickup_point", "status", "pickup_at", "total_rubles")
    list_display_links = ("order_number",)
    list_filter = ("status", "pickup_point", "created_at")
    list_select_related = ("customer", "pickup_point")
    date_hierarchy = "created_at"
    search_fields = ("id__exact", "customer__name", "customer__phone", "pickup_point__name")
    raw_id_fields = ("customer", "pickup_point")
    readonly_fields = ("status", "placed_at", "created_at", "updated_at", "updated_by", "total_rubles")
    fields = ("customer", "pickup_point", "pickup_at", *readonly_fields)
    inlines = (OrderItemInline,)
    ordering = ("-created_at",)
    actions = ("advance_orders", "cancel_orders")

    def get_queryset(self, request):
        return super().get_queryset(request).with_total()

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.status != Order.Status.DRAFT:
            return (*self.readonly_fields, "customer", "pickup_point", "pickup_at")
        return self.readonly_fields

    def has_change_permission(self, request, obj=None):
        return (obj is None or obj.status == Order.Status.DRAFT) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        obj.updated_by = audit_actor(request)
        obj.updated_at = timezone.now()
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        actor = audit_actor(request)
        items = formset.save(commit=False)
        for item in formset.deleted_objects:
            item.delete()
        for item in items:
            save_item(item, actor)
        formset.save_m2m()

    @admin.display(description="Заказ", ordering="id")
    def order_number(self, obj):
        return str(obj)

    @admin.display(description="Сумма, ₽", ordering="total_kopecks")
    def total_rubles(self, obj):
        return rubles(obj.total_kopecks) if obj and obj.pk else None

    @admin.action(description="Перевести на следующий этап")
    def advance_orders(self, request, queryset):
        self.transition_orders(request, queryset, {
            Order.Status.DRAFT: Order.Status.PLACED,
            Order.Status.PLACED: Order.Status.PREPARING,
            Order.Status.PREPARING: Order.Status.READY,
            Order.Status.READY: Order.Status.COMPLETED,
        })

    @admin.action(description="Отменить оформленные заказы")
    def cancel_orders(self, request, queryset):
        self.transition_orders(request, queryset, dict.fromkeys(
            (Order.Status.PLACED, Order.Status.PREPARING, Order.Status.READY), Order.Status.CANCELLED,
        ))

    def transition_orders(self, request, queryset, next_status):
        actor = audit_actor(request)
        changed = 0
        for order_id in list(queryset.values_list("pk", flat=True)):
            try:
                with transaction.atomic():
                    order = Order.objects.select_for_update().get(pk=order_id)
                    status = next_status.get(order.status)
                    if status is None:
                        self.message_user(request, f"{order}: для текущего статуса действие недоступно.", messages.WARNING)
                        continue
                    now = timezone.now()
                    update_fields = ["status", "updated_at", "updated_by"]
                    if status == Order.Status.PLACED:
                        if (
                            not order.pickup_point or not order.pickup_point.is_active
                            or not order.pickup_at or order.pickup_at <= now or not order.items.exists()
                        ):
                            self.message_user(
                                request, f"{order}: добавьте позиции и выберите открытую точку и будущее время.",
                                messages.WARNING,
                            )
                            continue
                        order.placed_at = now
                        update_fields.append("placed_at")
                    order._change_reason = f"{order.get_status_display()} → {status.label}"
                    order.status = status
                    order.updated_at = now
                    order.updated_by = actor
                    order.save(update_fields=update_fields)
                    changed += 1
            except IntegrityError:
                self.message_user(
                    request, f"Заказ № {order_id}: проверьте доступность и цены пицц в корзине.", messages.ERROR,
                )
        if changed:
            self.message_user(request, f"Обновлено заказов: {changed}.", messages.SUCCESS)


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    form = OrderItemForm
    list_display = ("id", "order", "pizza_name", "quantity", "row_total", "added_at")
    list_display_links = ("id", "pizza_name")
    list_filter = ("order__status", "added_at")
    list_select_related = ("order",)
    date_hierarchy = "added_at"
    search_fields = ("pizza_name", "order__id__exact", "order__customer__phone")
    raw_id_fields = ("order", "pizza")
    readonly_fields = ITEM_AUDIT_FIELDS
    fields = ("order", "pizza", "quantity", *readonly_fields)
    ordering = ("-added_at",)

    def get_readonly_fields(self, request, obj=None):
        return (*self.readonly_fields, "order", "pizza") if obj else self.readonly_fields

    def has_change_permission(self, request, obj=None):
        return (obj is None or obj.order.status == Order.Status.DRAFT) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return obj is not None and obj.order.status == Order.Status.DRAFT and super().has_delete_permission(request, obj)

    def save_model(self, request, obj, form, change):
        actor = audit_actor(request)
        save_item(obj, actor)
        touch_cart(obj.order_id, actor)

    def delete_model(self, request, obj):
        actor = audit_actor(request)
        order_id = obj.order_id
        super().delete_model(request, obj)
        touch_cart(order_id, actor)

    @admin.display(description="Сумма позиции, ₽")
    def row_total(self, obj):
        return rubles(obj.quantity * obj.unit_price_kopecks)


admin.site.unregister(User)


@admin.register(User)
class StaffAccountAdmin(UserAdmin):
    filter_horizontal = ("groups", "user_permissions")
