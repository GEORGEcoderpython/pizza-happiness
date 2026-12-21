# Лабораторная работа № 4. Главная страница «Пиццы счастья»

## Цель сайта и задачи главной страницы

Цель сайта — помочь покупателю выбрать пиццу и найти удобную точку самовывоза. Из анализа «Додо Пиццы» и «Пиццы Синицы» в первой лабораторной взяты каталог с карточками, раздел популярных товаров и сведения о точках выдачи. Для «Пиццы счастья» предусмотрен самовывоз в Москве.

| Задача | Виджет | Что видно и куда ведут ссылки |
| --- | --- | --- |
| Быстро выбрать популярную пиццу | «Популярные пиццы» | Три пронумерованные карточки с фото, названием, категорией, составом, диаметром и ценой. Название открывает карточку. «Весь рейтинг» ведёт на отдельную страницу. |
| Узнать, что появилось в меню | «Новинки» | Три недавно добавленные пиццы с фото, названием, категорией, диаметром и ценой. По ссылке «Все новинки» открывается меню с сортировкой по дате добавления. |
| Выбрать место самовывоза | «Точки самовывоза» | Три активные точки с названием, адресом, графиком и статусом. Название открывает страницу точки. Ссылка «Все адреса» ведёт к полному списку. |

Поле поиска расположено перед карточками популярных пицц. Кнопка «Найти пиццу» отправляет GET-запрос на страницу меню. Покупатель видит результаты, может сменить категорию или сортировку. При отсутствии совпадений предлагается сбросить условия. Карточки, навигация и формы адаптируются к ширине экрана. Поиск и ссылки работают с клавиатуры.

## Наполнение рабочей базы

Команда `seed_homepage` добавляет учебные данные в текущую базу `db.sqlite3`. Адреса и контакты в наборе демонстрационные. Повторный запуск сохраняет существующие записи и не добавляет дубликаты.

| Предметная таблица | Записей после наполнения | Назначение |
| --- | ---: | --- |
| `users` | 11 | Покупатели и администратор |
| `categories` | 10 | Категории меню |
| `pizzas` | 10 | Карточки меню, цены и PNG |
| `pickup_points` | 10 | Точки самовывоза |
| `orders` | 11 | Заказы разных статусов, в том числе корзина |
| `order_items` | 36 | Количество пицц по позициям заказа |

Минимум 10 записей выполнен для всех шести предметных таблиц. Служебные таблицы авторизации и сессий заполняются самим Django. Главная выводит поля из `pizzas`, `categories` и `pickup_points`. Для вычисления рейтинга дополнительно используются `orders` и `order_items`.

## Примеры QuerySet

**Доступные пиццы и категории карточек.** `filter()` выбирает доступные пиццы, `select_related()` загружает категорию тем же SQL-запросом. PNG загружаются через отдельный адрес карточки изображения.

```python
Pizza.objects.filter(is_active=True).select_related("category").defer("image_png")
```

**Новинки.** `order_by()` сортирует доступные позиции от самых недавно добавленных. При одинаковой дате первой идёт запись с большим ID, а срез оставляет три позиции.

```python
menu_pizzas().order_by("-created_at", "-pk")[:3]
```

**Категории в фильтре меню.** `distinct()` убирает повторы, возникающие при соединении категории с несколькими доступными пиццами.

```python
Category.objects.filter(pizzas__is_active=True).order_by("name").distinct()
```

**Рейтинг пицц.** `Sum()` суммирует количество пицц в выданных заказах. `annotate()` добавляет результат каждой карточке, а `filter()` исключает пиццы без выданных экземпляров.

```python
menu_pizzas().annotate(
    sold_quantity=Sum(
        "order_items__quantity",
        filter=Q(order_items__order__status=Order.Status.COMPLETED),
        default=0,
    ),
).filter(sold_quantity__gt=0).order_by("-sold_quantity", "name", "pk")[:3]
```

**Поиск.** Для каждого слова добавляется условие `Q()` по названию, составу или категории. Слова объединяются через `AND`, а поля для каждого слова — через `OR`. SQLite-функция `pizza_search_text` нормализует регистр кириллицы и приводит «ё» к «е». Например, «ПЕППЕРОНИ» находит «Пепперони» и «Двойную пепперони». Логика находится в [search.py](shop/search.py), запросы виджетов — в [views.py](shop/views.py).

## Бизнес-логика

1. **Рейтинг по факту выдачи.** Учитывается количество пицц в выданных заказах. Корзины, заказы в работе и отменённые заказы рейтинг не меняют. При равной сумме применяется сортировка по названию и ID. Скрытые пиццы из рейтинга исключаются.
2. **Открытая точка самовывоза.** Для ежедневного графика время сравнивается с текущим московским временем, открытые точки показываются первыми. Интервал 22:00–06:00 пересекает полночь и включает, например, 01:00, но заканчивается в 06:00. У точки с графиком произвольного формата показывается «См. график».

## Запуск и проверка

Из папки `lab2` в PowerShell выполните команды. Подготовленная рабочая база уже содержит учебные данные.

```powershell
.\.venv\Scripts\python.exe manage.py setup_lab
.\.venv\Scripts\python.exe manage.py seed_homepage
.\.venv\Scripts\python.exe manage.py runserver
```

Главная страница открывается на [127.0.0.1:8000](http://127.0.0.1:8000/). [Админка](http://127.0.0.1:8000/admin/) остаётся доступной по отдельному адресу.

Проверены запрос с кириллицей в верхнем регистре, пустой результат, переходы в карточки и точки, рейтинг по выданным заказам и ночное расписание. Верстка проверена в браузере на широком экране и при ширине 390 px.

Работа выполнена в локальной ветке `codex/lab4`. Первый коммит фиксирует состояние лабораторных № 1–3, второй содержит главную страницу, наполнение и отчёт. Воспроизвести рабочую БД можно командами выше.

## Иллюстрации

Фотографии сгенерированы встроенным ImageGen. В демонстрационных данных несколько карточек используют общую иллюстрацию подачи. [Папка изображений](shop/static/shop/img/)

Промпт для [hero.png](shop/static/shop/img/hero.png)

```text
Use case: ads-marketing. Asset type: panoramic website hero photograph for an independent takeaway pizza shop. Photorealistic editorial food photography, 2.8:1 ultra-wide crop. Background is matte dark forest green, almost black on the left (#101e18), softly textured vintage olive green cloth and floured dark table to the right. Entire left 52 percent is deliberately empty, uniformly dark and calm for headline overlay. On right half only, tight overhead/oblique shot of one irresistible, artisan neapolitan pizza with blistered golden charred crust, fresh basil, red tomato sauce and creamy melted mozzarella, a few scattered tomatoes and leaves in the top-right and lower-right, rustic natural side lighting, true-to-life food textures. Pizza large on right, tasteful crop along far right, visually defined round rim. High-end local restaurant art direction, warm savory top-lit food, natural film grain. No text, letters, logos, plates with lettering or graphics.
```

Для изображений [pepperoni.png](shop/static/shop/img/pepperoni.png), [margherita.png](shop/static/shop/img/margherita.png) и [cheese.png](shop/static/shop/img/cheese.png) использован один шаблон промпта с разными начинками.

```text
Use case: product-mockup. Asset type: square restaurant catalog photo, one pizza. Precisely centered direct overhead photograph of a WHOLE round artisan {topping}. It fills 78 percent of the square width, clearly separated from pale warm cream uniform backdrop (#f3e7d4). Consistent soft daylight, overhead flat-lay catalog food lighting. Photorealistic and mouthwatering. No props, no crockery, no hands, no text, no marks.
```

- `pepperoni` — `pepperoni, many glistening cup-and-char Italian pepperoni rounds on melted mozzarella and thin crust`
- `margherita` — `Margherita, red tomato sauce, milky irregular mozzarella and fresh dark green basil on blistered golden crust`
- `cheese` — `four-cheese pizza, richly mottled golden melted cheese, with little crumbles of blue cheese, no tomato or greens`
