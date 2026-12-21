from contextlib import closing
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from django.conf import settings
from django.core.management import BaseCommand, CommandError, call_command


def adapt_order_item_key(db):
    create_sql = db.execute(
        "SELECT sql FROM sqlite_schema WHERE name = 'order_items' AND type = 'table'",
    ).fetchone()
    if not create_sql or "PRIMARY KEY (order_id, pizza_id)" not in create_sql[0]:
        raise CommandError("Ожидалась таблица order_items из первой лабораторной.")
    table_sql = create_sql[0].replace(
        "CREATE TABLE order_items (",
        "CREATE TABLE order_items_new (id INTEGER PRIMARY KEY,",
        1,
    ).replace("PRIMARY KEY (order_id, pizza_id)", "UNIQUE (order_id, pizza_id)", 1)
    if "CREATE TABLE order_items_new" not in table_sql:
        raise CommandError("Не удалось распознать описание таблицы order_items.")

    triggers = db.execute("SELECT name, sql FROM sqlite_schema WHERE type = 'trigger'").fetchall()
    indexes = db.execute(
        "SELECT sql FROM sqlite_schema WHERE type = 'index' AND tbl_name = 'order_items' AND sql IS NOT NULL",
    ).fetchall()
    columns = ", ".join(
        f'"{column[1]}"' for column in db.execute("PRAGMA table_info(order_items)")
    )
    db.execute("PRAGMA foreign_keys = ON")
    with db:
        db.execute("BEGIN")
        for name, _ in triggers:
            quoted_name = name.replace('"', '""')
            db.execute(f'DROP TRIGGER "{quoted_name}"')
        db.execute(table_sql)
        db.execute(
            f"INSERT INTO order_items_new ({columns}) "
            f"SELECT {columns} FROM order_items ORDER BY order_id, pizza_id"
        )
        db.execute("DROP TABLE order_items")
        db.execute("ALTER TABLE order_items_new RENAME TO order_items")
        for (index_sql,) in indexes:
            db.execute(index_sql)
        for _, trigger_sql in triggers:
            db.execute(trigger_sql)
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise CommandError("Обнаружена нарушенная внешняя ссылка.")


class Command(BaseCommand):
    help = "Создаёт рабочую копию SQLite из первой лабораторной и добавляет таблицы Django."
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument("--source", type=Path, default=settings.BASE_DIR.parent / "pizza_happiness.sqlite3")

    def handle(self, *args, **options):
        source = options["source"].resolve()
        destination = Path(settings.DATABASES["default"]["NAME"]).resolve()
        if source == destination:
            raise CommandError("Укажите другой файл исходной базы.")
        fresh_database = not destination.exists()
        if fresh_database:
            if not source.is_file():
                raise CommandError(f"Исходная база не найдена: {source}")
            try:
                with TemporaryDirectory(dir=destination.parent) as temp:
                    copy_path = Path(temp) / "copy.sqlite3"
                    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
                        with closing(sqlite3.connect(copy_path)) as working:
                            original.backup(working)
                            adapt_order_item_key(working)
                    if os.name == "nt":
                        copy_path.rename(destination)
                    else:
                        destination.hardlink_to(copy_path)
            except (OSError, sqlite3.Error) as exc:
                raise CommandError(f"Не удалось скопировать базу: {exc}") from exc
            self.stdout.write(self.style.SUCCESS("Данные первой работы скопированы."))
        with closing(sqlite3.connect(destination.as_uri() + "?mode=ro", uri=True)) as db:
            info = db.execute("PRAGMA table_info(order_items)").fetchall()
            if not any(row[1] == "id" and row[5] == 1 for row in info):
                raise CommandError("Существующая db.sqlite3 несовместима. Сохраните её под другим именем.")
        call_command("migrate", interactive=False, verbosity=options["verbosity"])
        call_command("populate_history", "shop.Pizza", "shop.Order", verbosity=options["verbosity"])
        if fresh_database:
            call_command("refresh_catalog_photos", verbosity=options["verbosity"])
