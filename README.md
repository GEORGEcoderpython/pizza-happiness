# Пицца счастья

Учебный проект по дисциплине «Веб-разработка». Витрина пиццерии с самовывозом, защищённый каталог, административная часть и аналитика.

## Запуск в PowerShell

```powershell
cd lab2
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py setup_lab
.\.venv\Scripts\python.exe manage.py seed_homepage
.\.venv\Scripts\python.exe manage.py seed_crud_demo
.\.venv\Scripts\python.exe manage.py seed_analytics --count 180 --seed 7
.\.venv\Scripts\python.exe manage.py createsuperuser --username "+70000000001"
.\.venv\Scripts\python.exe manage.py runserver
```

Логин для создания суперпользователя совпадает с телефоном демонстрационного профиля администратора. Пароль задаётся локально при выполнении команды.

- Витрина — http://127.0.0.1:8000/
- Управление меню — http://127.0.0.1:8000/catalog/
- Административная панель — http://127.0.0.1:8000/admin/
- Аналитика самовывоза — http://127.0.0.1:8000/analytics/

`pizza_happiness.sqlite3` — исходная учебная база первой лабораторной. Рабочий файл `lab2/db.sqlite3` создаётся командой `setup_lab` и хранится локально. Отчёты и детали реализации находятся в [lab2](lab2/).
