from django.apps import AppConfig
from django.db.backends.signals import connection_created

from .search import install_sqlite_search


class ShopConfig(AppConfig):
    name = "shop"
    verbose_name = "Пицца счастья"

    def ready(self):
        connection_created.connect(install_sqlite_search, dispatch_uid="shop.sqlite_menu_search")

