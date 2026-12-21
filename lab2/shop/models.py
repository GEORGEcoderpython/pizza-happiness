from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Sum
from django.utils import timezone
from simple_history.models import HistoricalRecords


class Profile(models.Model):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Покупатель"
        ADMIN = "admin", "Администратор"

    id = models.AutoField("ID", primary_key=True)
    name = models.CharField("Имя", max_length=150)
    phone = models.CharField("Телефон", max_length=24, unique=True)
    role = models.CharField("Роль", max_length=8, choices=Role.choices, default=Role.CUSTOMER)
    created_at = models.DateTimeField("Создано", default=timezone.now)
    updated_at = models.DateTimeField("Изменено", default=timezone.now)
    updated_by = models.ForeignKey(
        "self", models.PROTECT, db_column="updated_by", verbose_name="Кто изменил",
        related_name="+", blank=True, null=True,
    )

    class Meta:
        managed = False
        db_table = "users"
        verbose_name = "Пользователь пиццерии"
        verbose_name_plural = "Пользователи пиццерии"

    def __str__(self):
        return f"{self.name} ({self.phone})"


class CatalogRecord(models.Model):
    id = models.AutoField("ID", primary_key=True)
    created_at = models.DateTimeField("Создано", default=timezone.now)
    created_by = models.ForeignKey(
        Profile, models.PROTECT, db_column="created_by", verbose_name="Кто создал", related_name="+",
    )
    updated_at = models.DateTimeField("Изменено", default=timezone.now)
    updated_by = models.ForeignKey(
        Profile, models.PROTECT, db_column="updated_by", verbose_name="Кто изменил", related_name="+",
    )

    class Meta:
        abstract = True


class Category(CatalogRecord):
    name = models.CharField("Название", max_length=120, unique=True)

    class Meta:
        managed = False
        db_table = "categories"
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        return self.name


class PickupPoint(CatalogRecord):
    name = models.CharField("Название", max_length=150)
    address = models.CharField("Адрес", max_length=250, unique=True)
    opening_hours = models.CharField("Часы работы", max_length=150)
    is_active = models.BooleanField("Точка доступна", default=True)

    class Meta:
        managed = False
        db_table = "pickup_points"
        verbose_name = "Точка самовывоза"
        verbose_name_plural = "Точки самовывоза"

    def __str__(self):
        return f"{self.name} — {self.address}"


class Pizza(CatalogRecord):
    category = models.ForeignKey(
        Category, models.PROTECT, verbose_name="Категория", related_name="pizzas",
    )
    name = models.CharField("Название", max_length=150)
    ingredients = models.TextField("Состав")
    diameter_cm = models.PositiveSmallIntegerField(
        "Диаметр, см", validators=[MinValueValidator(15), MaxValueValidator(60)],
    )
    price_kopecks = models.PositiveIntegerField(
        "Цена, коп.", validators=[MinValueValidator(1)],
    )
    image_png = models.BinaryField("Изображение PNG")
    image_alt = models.CharField("Описание изображения", max_length=250)
    is_active = models.BooleanField("Есть в меню", default=True)
    history = HistoricalRecords(excluded_fields=["image_png"])

    class Meta:
        managed = False
        db_table = "pizzas"
        verbose_name = "Пицца"
        verbose_name_plural = "Пиццы"
        constraints = [
            models.UniqueConstraint(fields=["name", "diameter_cm"], name="pizza_name_size_unique"),
        ]

    def __str__(self):
        return f"{self.name}, {self.diameter_cm} см"

    @property
    def price_rubles(self):
        return Decimal(self.price_kopecks) / 100


class OrderQuerySet(models.QuerySet):
    def with_total(self):
        return self.annotate(
            total_kopecks=Sum(F("items__quantity") * F("items__unit_price_kopecks"), default=0),
        )


class Order(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Корзина"
        PLACED = "placed", "Оформлен"
        PREPARING = "preparing", "Готовится"
        READY = "ready", "Готов к выдаче"
        COMPLETED = "completed", "Выдан"
        CANCELLED = "cancelled", "Отменён"

    id = models.AutoField("ID", primary_key=True)
    customer = models.ForeignKey(
        Profile, models.PROTECT, verbose_name="Покупатель", related_name="orders",
        limit_choices_to={"role": Profile.Role.CUSTOMER},
    )
    pickup_point = models.ForeignKey(
        PickupPoint, models.PROTECT, verbose_name="Точка самовывоза", related_name="orders",
        blank=True, null=True,
    )
    status = models.CharField("Статус", max_length=10, choices=Status.choices, default=Status.DRAFT)
    pickup_at = models.DateTimeField("Время самовывоза", blank=True, null=True)
    placed_at = models.DateTimeField("Время оформления", blank=True, null=True)
    created_at = models.DateTimeField("Создано", default=timezone.now)
    updated_at = models.DateTimeField("Изменено", default=timezone.now)
    updated_by = models.ForeignKey(
        Profile, models.PROTECT, db_column="updated_by", verbose_name="Кто изменил", related_name="+",
    )
    pizzas = models.ManyToManyField(
        Pizza, through="OrderItem", related_name="orders", verbose_name="Пиццы", blank=True,
    )
    objects = OrderQuerySet.as_manager()
    history = HistoricalRecords()

    class Meta:
        managed = False
        db_table = "orders"
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"
        constraints = [
            models.UniqueConstraint(
                fields=["customer"], condition=models.Q(status="draft"), name="one_cart_per_customer",
            ),
        ]

    def __str__(self):
        return f"Заказ № {self.pk}" if self.pk else "Новый заказ"


class OrderItem(models.Model):
    id = models.AutoField("ID", primary_key=True)
    order = models.ForeignKey(Order, models.PROTECT, verbose_name="Заказ", related_name="items")
    pizza = models.ForeignKey(Pizza, models.PROTECT, verbose_name="Пицца", related_name="order_items")
    quantity = models.PositiveSmallIntegerField(
        "Количество", validators=[MinValueValidator(1), MaxValueValidator(99)],
    )
    pizza_name = models.CharField("Название при оформлении", max_length=150)
    diameter_cm = models.PositiveSmallIntegerField("Диаметр при оформлении, см")
    unit_price_kopecks = models.PositiveIntegerField("Цена за штуку при оформлении, коп.")
    added_at = models.DateTimeField("Добавлено", default=timezone.now)
    added_by = models.ForeignKey(
        Profile, models.PROTECT, db_column="added_by", verbose_name="Кто добавил", related_name="+",
    )
    updated_at = models.DateTimeField("Изменено", default=timezone.now)
    updated_by = models.ForeignKey(
        Profile, models.PROTECT, db_column="updated_by", verbose_name="Кто изменил", related_name="+",
    )

    class Meta:
        managed = False
        db_table = "order_items"
        verbose_name = "Позиция заказа"
        verbose_name_plural = "Позиции заказов"
        constraints = [
            models.UniqueConstraint(fields=["order", "pizza"], name="one_pizza_per_order"),
        ]

    def __str__(self):
        return f"{self.pizza_name} × {self.quantity}" if self.pizza_name else "Новая позиция"

