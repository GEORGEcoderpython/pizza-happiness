from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path, reverse_lazy

from . import analytics, catalog_views, views
from .forms import CatalogLoginForm


app_name = "shop"

urlpatterns = [
    path("", views.home, name="home"),
    path("menu/", views.menu, name="menu"),
    path("popular/", views.popular, name="popular"),
    path("analytics/", analytics.dashboard, name="analytics"),
    path("menu/<int:pk>/", views.pizza_detail, name="pizza"),
    path("menu/<int:pk>/image/", views.pizza_image, name="pizza_image"),
    path("pickup/", views.pickup_list, name="pickups"),
    path("pickup/<int:pk>/", views.pickup_detail, name="pickup"),
    path("catalog/login/", LoginView.as_view(
        template_name="shop/catalog_login.html", authentication_form=CatalogLoginForm,
        next_page=reverse_lazy("shop:catalog_list"),
    ), name="catalog_login"),
    path("catalog/logout/", LogoutView.as_view(next_page=reverse_lazy("shop:home")), name="catalog_logout"),
    path("catalog/", catalog_views.catalog_list, name="catalog_list"),
    path("catalog/add/", catalog_views.catalog_create, name="catalog_create"),
    path("catalog/<int:pk>/", catalog_views.catalog_detail, name="catalog_detail"),
    path("catalog/<int:pk>/edit/", catalog_views.catalog_edit, name="catalog_edit"),
    path("catalog/<int:pk>/delete/", catalog_views.catalog_delete, name="catalog_delete"),
    path("catalog/<int:pk>/image/", catalog_views.catalog_image, name="catalog_image"),
]
