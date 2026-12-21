from django.db import migrations
from django.utils import timezone


def rename_point(apps, schema_editor, old_name, new_name):
    connection = schema_editor.connection
    if "pickup_points" not in connection.introspection.table_names():
        return
    point = apps.get_model("shop", "PickupPoint")
    point.objects.using(connection.alias).filter(
        pk=1, name=old_name, address="Москва, ул. Примерная, 10",
    ).update(name=new_name, updated_at=timezone.now())


def rename_to_kitay_gorod(apps, schema_editor):
    rename_point(apps, schema_editor, "Центр", "Китай-город")


def rename_to_centre(apps, schema_editor):
    rename_point(apps, schema_editor, "Китай-город", "Центр")


class Migration(migrations.Migration):
    dependencies = [("shop", "0002_unique_pizza_ids")]
    operations = [migrations.RunPython(rename_to_kitay_gorod, rename_to_centre)]
