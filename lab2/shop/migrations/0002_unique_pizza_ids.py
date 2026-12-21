from django.db import migrations, transaction


def rebuild_pizzas(schema_editor, *, autoincrement):
    connection = schema_editor.connection
    with transaction.atomic(using=connection.alias), connection.cursor() as cursor:
        cursor.execute("SELECT sql FROM sqlite_schema WHERE type = 'table' AND name = 'pizzas'")
        definition = cursor.fetchone()
        if definition is None:
            return  # Unmanaged tables are absent in a new Django test database.
        original = definition[0]
        old_key, new_key = "id INTEGER PRIMARY KEY,", "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        if not autoincrement:
            old_key, new_key = new_key, old_key
        if old_key not in original:
            raise RuntimeError("Не удалось распознать первичный ключ таблицы pizzas.")
        new_table = "CREATE TABLE pizzas_new " + original[original.index("("):]
        new_table = new_table.replace(old_key, new_key, 1)

        cursor.execute("PRAGMA table_info(pizzas)")
        columns = ", ".join(schema_editor.quote_name(row[1]) for row in cursor.fetchall())
        cursor.execute("SELECT sql FROM sqlite_schema WHERE tbl_name = 'pizzas' AND type = 'index' AND sql IS NOT NULL")
        indexes = cursor.fetchall()
        cursor.execute("SELECT name, sql FROM sqlite_schema WHERE type = 'trigger'")
        triggers = cursor.fetchall()
        for name, _ in triggers:
            cursor.execute(f"DROP TRIGGER {schema_editor.quote_name(name)}")
        cursor.execute(new_table)
        cursor.execute(f"INSERT INTO pizzas_new ({columns}) SELECT {columns} FROM pizzas")
        cursor.execute("DROP TABLE pizzas")
        cursor.execute("ALTER TABLE pizzas_new RENAME TO pizzas")
        for (sql,) in indexes:
            cursor.execute(sql)
        for _, sql in triggers:
            cursor.execute(sql)
        if autoincrement:
            # История может содержать идентификаторы ранее удалённых пицц.
            cursor.execute("SELECT COALESCE(MAX(id), 0) FROM shop_historicalpizza")
            highest_historical_id = cursor.fetchone()[0]
            cursor.execute("UPDATE sqlite_sequence SET seq = MAX(seq, %s) WHERE name = 'pizzas'", [highest_historical_id])
            if cursor.rowcount == 0:
                cursor.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('pizzas', %s)", [highest_historical_id])
        connection.check_constraints()


def enable_autoincrement(apps, schema_editor):
    rebuild_pizzas(schema_editor, autoincrement=True)


def disable_autoincrement(apps, schema_editor):
    rebuild_pizzas(schema_editor, autoincrement=False)


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("shop", "0001_initial")]
    operations = [migrations.RunPython(enable_autoincrement, disable_autoincrement)]
