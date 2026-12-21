from django.core.management import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from shop.demo_assets import CATALOG_PHOTOS, catalog_pizza_photo
from shop.models import Pizza, Profile


class Command(BaseCommand):
    help = "Обновляет фотографии известных учебных позиций каталога."

    @transaction.atomic
    def handle(self, *args, **options):
        actor = Profile.objects.filter(role=Profile.Role.ADMIN).order_by("pk").first()
        if actor is None:
            raise CommandError("Сначала выполните manage.py setup_lab.")
        pizzas = Pizza.objects.filter(name__in=CATALOG_PHOTOS, diameter_cm=30).order_by("pk")
        count = 0
        for pizza in pizzas.iterator():
            photo = catalog_pizza_photo(pizza.name)
            if pizza.image_png == photo["image_png"] and pizza.image_alt == photo["image_alt"]:
                continue
            pizza.image_png = photo["image_png"]
            pizza.image_alt = photo["image_alt"]
            pizza.updated_at = timezone.now()
            pizza.updated_by = actor
            pizza._change_reason = "Обновление фотографий каталога"
            pizza.save(update_fields=("image_png", "image_alt", "updated_at", "updated_by"))
            count += 1
        self.stdout.write(self.style.SUCCESS(f"Обновлено фото и описаний: {count}."))
