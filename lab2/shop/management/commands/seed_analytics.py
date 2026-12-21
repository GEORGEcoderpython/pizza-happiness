from datetime import date, datetime, time, timedelta

from django.core.management import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from faker import Faker

from shop.models import Order, OrderItem, PickupPoint, Pizza, Profile
from shop.pickup_hours import pickup_status


FAKER_PHONE_PREFIX = "+700007"


class Command(BaseCommand):
    help = "Наполняет панель аналитики воспроизводимой выборкой учебных заказов через Faker."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=180, help="Размер выборки заказов, от 1 до 500.")
        parser.add_argument("--seed", type=int, default=7, help="Начальное состояние генератора Faker.")
        parser.add_argument("--end-date", type=date.fromisoformat, help="Последний день выборки в формате ГГГГ-ММ-ДД.")

    @transaction.atomic
    def handle(self, *args, **options):
        count = options["count"]
        if not 1 <= count <= 500:
            raise CommandError("--count должен быть между 1 и 500.")
        end = options["end_date"] or timezone.localdate() - timedelta(days=1)
        if end >= timezone.localdate():
            raise CommandError("--end-date должен быть раньше текущей даты.")

        actor = Profile.objects.filter(role=Profile.Role.ADMIN).order_by("pk").first()
        ordered_pizza_ids = OrderItem.objects.exclude(
            order__customer__phone__startswith=FAKER_PHONE_PREFIX,
        ).values("pizza_id")
        pizzas = list(Pizza.objects.filter(
            is_active=True, pk__in=ordered_pizza_ids,
        ).only("name", "diameter_cm", "price_kopecks").order_by("pk"))
        points = list(PickupPoint.objects.filter(is_active=True).order_by("pk"))
        if actor is None or not pizzas or not points:
            raise CommandError("Сначала выполните setup_lab и seed_homepage.")

        fake = Faker("ru_RU")
        fake.seed_instance(options["seed"])
        zone = timezone.get_current_timezone()
        start = end - timedelta(days=28)
        phones = [f"{FAKER_PHONE_PREFIX}{index:05d}" for index in range(1, count + 1)]
        existing = set(Profile.objects.filter(phone__in=phones, orders__isnull=False).values_list("phone", flat=True))
        inserted = 0
        item_count = 0
        for phone in phones:
            name = fake.first_name()
            day = fake.date_between_dates(date_start=start, date_end=end)
            placed = fake.date_time_between_dates(
                datetime_start=datetime.combine(day, time(12), zone),
                datetime_end=datetime.combine(day, time(18), zone),
                tzinfo=zone,
            )
            pickup = placed + timedelta(minutes=fake.random_int(min=30, max=65))
            matching_points = [
                point for point in points
                if pickup_status(point.opening_hours, pickup.time()) is True
            ]
            # Всегда выполняем одинаковое число обращений к генератору при повторном запуске.
            point = fake.random_element(matching_points or points)
            selection = fake.random_elements(pizzas, length=fake.random_int(min=1, max=min(4, len(pizzas))), unique=True)
            quantities = [fake.random_int(min=1, max=3) for _ in selection]
            completed = fake.random_int(min=1, max=100) <= 86
            if phone in existing:
                continue
            if not matching_points:
                raise CommandError("Нет точки, открытой в сгенерированное время. Проверьте часы самовывоза.")
            customer, _ = Profile.objects.get_or_create(
                phone=phone,
                defaults={"name": name, "created_at": placed, "updated_at": placed, "updated_by": actor},
            )
            order = Order(
                customer=customer, pickup_point=point, pickup_at=pickup,
                created_at=placed, updated_at=placed, updated_by=actor,
            )
            order._history_date = placed
            order._change_reason = "Учебная выборка Faker"
            order.save()
            for pizza, quantity in zip(selection, quantities):
                OrderItem.objects.create(
                    order=order, pizza=pizza, quantity=quantity, pizza_name=pizza.name,
                    diameter_cm=pizza.diameter_cm, unit_price_kopecks=pizza.price_kopecks,
                    added_at=placed, added_by=actor, updated_at=placed, updated_by=actor,
                )
            order.placed_at = placed
            states = [(Order.Status.PLACED, placed)]
            if completed:
                states.extend([
                    (Order.Status.PREPARING, placed + timedelta(minutes=5)),
                    (Order.Status.READY, pickup - timedelta(minutes=5)),
                    (Order.Status.COMPLETED, pickup),
                ])
            else:
                states.append((Order.Status.CANCELLED, placed + timedelta(minutes=8)))
            for status, timestamp in states:
                order.status = status
                order.updated_at = timestamp
                order._history_date = timestamp
                order.save(update_fields=("status", "placed_at", "updated_at"))
            inserted += 1
            item_count += len(selection)
        self.stdout.write(self.style.SUCCESS(f"Добавлено заказов: {inserted}. Позиций: {item_count}."))
