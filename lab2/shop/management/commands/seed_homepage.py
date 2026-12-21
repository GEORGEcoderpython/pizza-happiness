from datetime import timedelta
from pathlib import Path

from django.core.management import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from shop.models import Category, Order, OrderItem, PickupPoint, Pizza, Profile


PIZZAS = [
    ("Пряные", "Двойная пепперони", "Двойная порция пепперони, моцарелла и томатный соус", 74900, "pepperoni"),
    ("Фирменные", "Маргарита с бураттой", "Буратта, томаты, свежий базилик и оливковое масло", 62900, "margherita"),
    ("Сырные", "Четыре сыра", "Моцарелла, пармезан, горгонзола и чеддер", 68900, "cheese"),
    ("С грибами", "Грибная с трюфелем", "Шампиньоны, моцарелла, сливочный соус и трюфельное масло", 77900, "cheese"),
    ("С птицей", "Цыплёнок и песто", "Курица, соус песто, томаты и моцарелла", 71900, "margherita"),
    ("С печёными овощами", "Овощи из печи", "Баклажаны, цукини, томаты, болгарский перец и соус песто", 65900, "margherita"),
    ("Острые", "Острая салями", "Салями, халапеньо, моцарелла и томатный соус", 73900, "pepperoni"),
    ("С морепродуктами", "Креветки и сливки", "Креветки, моцарелла, чеснок и сливочный соус", 84900, "cheese"),
]

POINTS = [
    ("Арбат", "Москва, пер. Печной, 18", "10:00–23:00"),
    ("Белорусская", "Москва, ул. Солнечная, 24", "09:00–23:00"),
    ("Вокзальная", "Москва, пл. Вокзальная, 3", "22:00–06:00"),
    ("Динамо", "Москва, ул. Каштановая, 12", "10:00–22:00"),
    ("Парк культуры", "Москва, пер. Кленовый, 8", "11:00–22:00"),
    ("Сокол", "Москва, ул. Тёплая, 27", "10:00–23:00"),
    ("Таганская", "Москва, ул. Кирпичная, 9", "10:00–22:00"),
    ("Чистые пруды", "Москва, пер. Липовый, 15", "11:00–23:00"),
]

CUSTOMERS = ("Елена", "Михаил", "Ольга", "Павел", "Дарья", "Роман", "Нина", "Алексей")


class Command(BaseCommand):
    help = "Добавляет демонстрационные позиции меню, точки, покупателей и заказы для лабораторной № 4."

    @transaction.atomic
    def handle(self, *args, **options):
        actor = Profile.objects.filter(role=Profile.Role.ADMIN).order_by("pk").first()
        if actor is None:
            raise CommandError("Сначала выполните manage.py setup_lab.")
        editor = {"created_by": actor, "updated_by": actor}
        now = timezone.now()
        assets = Path(__file__).resolve().parents[2] / "static" / "shop" / "img"
        photos = {}
        for photo_name in ("pepperoni", "margherita", "cheese"):
            path = assets / f"{photo_name}.png"
            if not path.is_file():
                raise CommandError(f"Файл изображения не найден: {path.name}")
            photos[photo_name] = path.read_bytes()

        pizzas = []
        for index, (category, name, ingredients, price, photo) in enumerate(PIZZAS):
            category, _ = Category.objects.get_or_create(name=category, defaults=editor)
            pizza, _ = Pizza.objects.get_or_create(
                name=name, diameter_cm=30,
                defaults={
                    **editor, "category": category, "ingredients": ingredients, "price_kopecks": price,
                    "image_png": photos[photo], "image_alt": f"Пицца «{name}», иллюстрация подачи",
                    "created_at": now - timedelta(hours=len(PIZZAS) - index),
                },
            )
            pizzas.append(pizza)

        points = []
        for name, address, hours in POINTS:
            point, _ = PickupPoint.objects.get_or_create(
                address=address,
                defaults={**editor, "name": name, "opening_hours": f"Ежедневно {hours} (МСК)"},
            )
            points.append(point)

        for index, name in enumerate(CUSTOMERS):
            customer, _ = Profile.objects.get_or_create(
                phone=f"+700000001{index:02}", defaults={"name": name, "updated_by": actor},
            )
            if Order.objects.filter(customer=customer).exists():
                continue
            start = now - timedelta(days=9 - index)
            order = Order.objects.create(
                customer=customer, pickup_point=points[index], pickup_at=start + timedelta(hours=1),
                created_at=start, updated_at=start, updated_by=actor,
            )
            quantities = (3 + index % 3, 2, 1)
            for pizza, quantity in zip(pizzas[:3] + [pizzas[3 + index % 5]], quantities + (1,)):
                OrderItem.objects.create(
                    order=order, pizza=pizza, quantity=quantity, pizza_name=pizza.name,
                    diameter_cm=pizza.diameter_cm, unit_price_kopecks=pizza.price_kopecks,
                    added_at=start, added_by=actor, updated_at=start, updated_by=actor,
                )
            if not all(pizza.is_active for pizza in pizzas[:3] + [pizzas[3 + index % 5]]):
                raise CommandError("Для первого наполнения меню демонстрационные пиццы должны быть доступны.")
            order.placed_at = start + timedelta(minutes=5)
            status_path = [
                (Order.Status.PLACED, 5),
                (Order.Status.PREPARING, 15),
            ]
            if index == 7:
                status_path.append((Order.Status.CANCELLED, 20))
            else:
                status_path.append((Order.Status.READY, 50))
                if index != 6:
                    status_path.append((Order.Status.COMPLETED, 62))
            for status, minutes in status_path:
                order.status = status
                order.updated_at = start + timedelta(minutes=minutes)
                order.save(update_fields=["status", "updated_at", "placed_at"])

        for model in (Profile, Category, PickupPoint, Pizza, Order, OrderItem):
            self.stdout.write(f"{model._meta.db_table}: {model.objects.count()}")
