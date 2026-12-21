from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef, ProtectedError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .accounts import catalog_permission
from .demo_assets import demo_pizza_image
from .forms import CatalogPizzaForm
from .models import OrderItem, Pizza
from .search import search_menu


def catalog_pizzas():
    return Pizza.objects.select_related("category").defer("image_png").annotate(
        has_orders=Exists(OrderItem.objects.filter(pizza_id=OuterRef("pk"))),
    )


@never_cache
@require_safe
@catalog_permission()
def catalog_list(request, actor):
    query = request.GET.get("q", "")[:120].strip()
    pizzas = search_menu(catalog_pizzas(), query).order_by("-created_at", "-pk")
    page = Paginator(pizzas, 12).get_page(request.GET.get("page"))
    return render(request, "shop/catalog_list.html", {"page": page, "query": query})


@never_cache
@require_safe
@catalog_permission()
def catalog_detail(request, pk, actor):
    pizzas = catalog_pizzas().select_related(
        "created_by", "updated_by", "category__created_by", "category__updated_by",
    )
    pizza = get_object_or_404(pizzas, pk=pk)
    return render(request, "shop/pizza_detail.html", {"pizza": pizza, "managing": True})


@never_cache
@require_safe
@catalog_permission()
def catalog_image(request, pk, actor):
    pizza = get_object_or_404(Pizza.objects.only("image_png"), pk=pk)
    return HttpResponse(bytes(pizza.image_png), content_type="image/png")


def write_catalog_pizza(request, actor, pizza=None):
    editing = pizza is not None
    submitted = request.method == "POST"
    form = CatalogPizzaForm(
        request.POST if submitted else None,
        request.FILES if submitted else None,
        instance=pizza,
    )
    if submitted and form.is_valid():
        record = form.save(commit=False)
        record.updated_at = timezone.now()
        record.updated_by = actor
        if not editing:
            record.created_by = actor
            if not record.image_png:
                record.image_png = demo_pizza_image()
        record._change_reason = "Редактирование карточки на сайте" if editing else "Добавление карточки на сайте"
        try:
            with transaction.atomic():
                record.save(force_update=editing)
        except IntegrityError:
            form.add_error(None, "Не удалось сохранить карточку. Проверьте название, диаметр и категорию.")
        else:
            verb = "обновлена" if editing else "добавлена"
            messages.success(request, f"Пицца «{record.name}» {verb}.")
            return redirect("shop:catalog_detail", pk=record.pk)
    return render(request, "shop/catalog_form.html", {"form": form, "pizza": pizza})


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@catalog_permission("add")
def catalog_create(request, actor):
    return write_catalog_pizza(request, actor)


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@catalog_permission("change")
def catalog_edit(request, pk, actor):
    pizza = get_object_or_404(Pizza.objects.defer("image_png"), pk=pk)
    return write_catalog_pizza(request, actor, pizza)


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@catalog_permission("delete")
def catalog_delete(request, pk, actor):
    pizza = get_object_or_404(catalog_pizzas(), pk=pk)
    if pizza.has_orders:
        messages.warning(request, "Пицца входит в заказ. Её можно скрыть, сняв отметку «Есть в меню».")
        return redirect("shop:catalog_detail", pk=pk)
    if request.method == "POST":
        name = pizza.name
        pizza._change_reason = "Удаление карточки на сайте"
        try:
            with transaction.atomic():
                pizza.delete()
        except (ProtectedError, IntegrityError):
            messages.warning(request, "Удаление отменено: пицца используется в заказе.")
            return redirect("shop:catalog_detail", pk=pk)
        messages.success(request, f"Пицца «{name}» удалена.")
        return redirect("shop:catalog_list")
    return render(request, "shop/catalog_confirm_delete.html", {"pizza": pizza})
