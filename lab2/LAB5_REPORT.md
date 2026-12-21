# Лабораторная работа № 5. Адаптация Bootstrap-шаблона

## Выбор шаблона

Для «Пиццы счастья» выбран **Yummy** из ресторанных шаблонов BootstrapMade. У него есть двухколоночный первый экран, меню с вкладками и блок контактных карточек. Эти части подходят для пиццерии с самовывозом. Структура блоков перенесена из публичного демо в Django-шаблоны. В подвале сохранена подпись Designed by BootstrapMade. [Карточка Yummy](https://bootstrapmade.com/yummy-bootstrap-restaurant-website-template/) · [Демо](https://bootstrapmade.com/content/demo/Yummy/) · [Лицензия](https://bootstrapmade.com/license/)

## Работа с Bootstrap

Использован **Bootstrap 5.3.8**. В шаблонах `container` задаёт ширину, `row` формирует ряд, а классы `col-lg-5`, `col-lg-6` и `row-cols-*` меняют раскладку по ширине экрана. `navbar-expand-lg` и Collapse переключают вид навигации. Tabs меняет подборку пицц, Modal открывает ролик, а Input Group объединяет поле поиска и кнопку отправки. Собственные цвета, типографика и оформление карточек заданы в [storefront.css](shop/static/shop/storefront.css). [Сетка](https://getbootstrap.com/docs/5.3/layout/grid/) · [Вкладки](https://getbootstrap.com/docs/5.3/components/navs-tabs/) · [Модальные окна](https://getbootstrap.com/docs/5.3/components/modal/)

## Что адаптировано

| Блок Yummy | Реализация «Пиццы счастья» |
| --- | --- |
| Header | Русскоязычная навигация, название пиццерии и переход к точкам. На узком экране меню раскрывается кнопкой. |
| Hero | Слева заголовок и ссылки на меню и ролик о самовывозе, справа новая фотография пиццы. |
| Menu | Две вкладки с популярными пиццами и новинками из SQLite. Карточка показывает фото, состав, размер и цену в рублях. Поиск отправляет запрос в каталог. |
| Contact | В карточках точек из учебной базы показаны адрес, график и текущий статус работы. |
| Footer | Название пиццерии, город и подпись автора шаблона. |

Текст витрины переведён и переписан под сценарий выбора пиццы и самовывоза. Для заголовков выбран **Playfair Display**, для основного текста и элементов управления — **Manrope**. Обе гарнитуры взяты из Google Fonts и подключены локально с кириллическими наборами WOFF2. Сайт загружает файлы Bootstrap, шрифты и медиа из каталога Django static. [Playfair Display](https://fonts.google.com/specimen/Playfair+Display) · [Manrope](https://fonts.google.com/specimen/Manrope)

Демонстрационные фотографии блюд заменены изображениями пицц из базы, иконки подобраны для меню, поиска и самовывоза из [Bootstrap Icons](https://icons.getbootstrap.com/). Встроенное демонстрационное видео заменено [роликом о самовывозе](shop/static/shop/video/pickup.webm). В нём три шага, проиллюстрированные фотографиями проекта. Ролик запускается по запросу и останавливается при закрытии окна.

Новая фотография первого экрана создана встроенным ImageGen и сохранена в [yummy-hero.png](shop/static/shop/img/yummy-hero.png).

```text
Use case: ads-marketing. Asset type: square hero photograph for a modern neighborhood pizza takeaway website, full-bleed editorial food photography. Overhead slightly oblique view of one whole artisan pizza with blistered golden charred crust, rich tomato sauce, creamy burrata and fresh bright basil. A vintage mahogany-red and muted cream checked kitchen cloth runs diagonally beneath it, near the corner of a matte deep forest green table. Golden side light, tactile baked crust and natural film grain. Strong clear centered composition with the entire round pizza inside frame, generous but not excessive edge breathing room. Chic independent pizzeria visual identity. No lettering, no typography, no logos, no packaging, no hands, no watermark.
```

## Проверка

В Edge проверены настольная версия и версия шириной 390 px, раскрытие мобильной навигации, переключение вкладок мышью и клавиатурой, запуск и остановка ролика, загрузка кириллических шрифтов, поиск по базе и переходы на карточки пицц и точек. Главная загружает оформление и медиа локально. Команда `manage.py check` завершилась без ошибок.
