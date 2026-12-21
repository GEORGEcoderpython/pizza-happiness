from django.urls import path

from . import views


app_name = "shop"

urlpatterns = [
    path("", views.home, name="home"),
    path("menu/", views.menu, name="menu"),
    path("popular/", views.popular, name="popular"),
    path("menu/<int:pk>/", views.pizza_detail, name="pizza"),
    path("menu/<int:pk>/image/", views.pizza_image, name="pizza_image"),
    path("pickup/", views.pickup_list, name="pickups"),
    path("pickup/<int:pk>/", views.pickup_detail, name="pickup"),
]
