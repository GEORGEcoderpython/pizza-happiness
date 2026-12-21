from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_safe

from .models import Category, Order, PickupPoint, Pizza
from .pickup_hours import pickup_status
from .search import search_menu


HOME_WIDGET_SIZE = 3


def menu_pizzas():
    return Pizza.objects.filter(is_active=True).select_related("category").defer("image_png")


def popular_pizzas():
    return menu_pizzas().annotate(
        sold_quantity=Sum(
            "order_items__quantity",
            filter=Q(order_items__order__status=Order.Status.COMPLETED),
            default=0,
        ),
    ).filter(sold_quantity__gt=0).order_by("-sold_quantity", "name", "pk")


def available_pickups():
    points = list(PickupPoint.objects.filter(is_active=True).order_by("name", "pk"))
    local_time = timezone.localtime().time()
    for point in points:
        point.is_open_now = pickup_status(point.opening_hours, local_time)
    # Точки с подтверждённым временем работы показываем раньше закрытых и неизвестных.
    return sorted(points, key=lambda point: point.is_open_now is not True)


@require_safe
def home(request):
    return render(request, "shop/home.html", {
        "popular": popular_pizzas()[:HOME_WIDGET_SIZE],
        "new_pizzas": menu_pizzas().order_by("-created_at", "-pk")[:HOME_WIDGET_SIZE],
        "points": available_pickups()[:HOME_WIDGET_SIZE],
    })


@require_safe
def menu(request):
    query = request.GET.get("q", "")[:120].strip()
    sort = request.GET.get("sort", "")
    category_id = request.GET.get("category", "")
    pizzas = search_menu(menu_pizzas(), query)
    if category_id.isascii() and category_id.isdigit() and len(category_id) <= 9:
        pizzas = pizzas.filter(category_id=int(category_id))
    else:
        category_id = ""
    if sort == "new":
        pizzas = pizzas.order_by("-created_at", "-pk")
    elif sort == "price":
        pizzas = pizzas.order_by("price_kopecks", "name", "pk")
    else:
        sort = ""
        pizzas = pizzas.order_by("name", "pk")
    page = Paginator(pizzas, 12).get_page(request.GET.get("page"))
    return render(request, "shop/menu.html", {
        "page": page,
        "query": query,
        "sort": sort,
        "category_id": category_id,
        "categories": Category.objects.filter(pizzas__is_active=True).order_by("name").distinct(),
    })


@require_safe
def popular(request):
    return render(request, "shop/popular.html", {"pizzas": popular_pizzas()})


@require_safe
def pizza_detail(request, pk):
    pizza = get_object_or_404(menu_pizzas(), pk=pk)
    return render(request, "shop/pizza_detail.html", {"pizza": pizza})


@require_safe
@cache_control(max_age=120)
def pizza_image(request, pk):
    pizza = get_object_or_404(Pizza.objects.filter(is_active=True).only("image_png"), pk=pk)
    return HttpResponse(bytes(pizza.image_png), content_type="image/png")


@require_safe
def pickup_list(request):
    return render(request, "shop/pickup_list.html", {"points": available_pickups()})


@require_safe
def pickup_detail(request, pk):
    point = get_object_or_404(PickupPoint, pk=pk, is_active=True)
    point.is_open_now = pickup_status(point.opening_hours, timezone.localtime().time())
    return render(request, "shop/pickup_detail.html", {"point": point})
