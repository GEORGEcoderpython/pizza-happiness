from django.core.management import BaseCommand, CommandError

from shop.demo_assets import demo_pizza_image
from shop.models import Category, Pizza, Profile


class Command(BaseCommand):
    help = "Добавляет учебную пиццу без заказов для демонстрации редактирования и удаления."

    def handle(self, *args, **options):
        actor = Profile.objects.filter(role=Profile.Role.ADMIN).order_by("pk").first()
        category = Category.objects.filter(name="Классические").first()
        if actor is None or category is None:
            raise CommandError("Сначала выполните manage.py setup_lab.")
        for name in ("Римская с томатами", "Римская с базиликом"):
            pizza, _ = Pizza.objects.get_or_create(
                name=name,
                diameter_cm=30,
                defaults={
                    "category": category,
                    "ingredients": "Томаты, моцарелла, свежий базилик и томатный соус",
                    "price_kopecks": 57900,
                    "image_png": demo_pizza_image(),
                    "image_alt": "Пицца с томатами, моцареллой и базиликом",
                    "created_by": actor,
                    "updated_by": actor,
                },
            )
            if not pizza.order_items.exists():
                self.stdout.write(f"Карточка для демонстрации: № {pizza.pk}, {pizza.name}.")
                return
        raise CommandError("Учебные карточки уже используются в заказах. Добавьте отдельную карточку для удаления.")
