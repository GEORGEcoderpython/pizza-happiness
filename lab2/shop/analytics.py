from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db.models import Count, F, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import render
from django.utils import dateformat, timezone
from django.views.decorators.http import require_safe

from .models import Order, OrderItem, PickupPoint


PERIODS = {"7": "7 дней", "30": "30 дней", "90": "90 дней"}


@require_safe
def dashboard(request):
    period = request.GET.get("days", "30")
    if period not in PERIODS:
        period = "30"
    points = list(PickupPoint.objects.order_by("name", "pk").values("id", "name"))
    points_by_id = {str(point["id"]): point for point in points}
    point_id = request.GET.get("pickup", "")
    selected_point = points_by_id.get(point_id)

    zone = timezone.get_current_timezone()
    today = timezone.localdate()
    first = today - timedelta(days=int(period) - 1)
    starts = datetime.combine(first, time.min, zone)
    ends = datetime.combine(today + timedelta(days=1), time.min, zone)
    orders = Order.objects.filter(placed_at__gte=starts, placed_at__lt=ends).exclude(status=Order.Status.DRAFT)
    if selected_point:
        orders = orders.filter(pickup_point_id=selected_point["id"])
    completed = Q(status=Order.Status.COMPLETED)
    stats = orders.aggregate(placed=Count("pk"), issued=Count("pk", filter=completed))
    sold_items = OrderItem.objects.filter(order__in=orders.filter(completed))
    kop = sold_items.aggregate(sum=Sum(F("quantity") * F("unit_price_kopecks"), default=0))["sum"]
    revenue = Decimal(kop) / 100
    average = revenue / stats["issued"] if stats["issued"] else None

    grouped = orders.annotate(day=TruncDate("placed_at", tzinfo=zone)).values("day").annotate(
        placed=Count("pk"),
        issued=Count("pk", filter=completed),
    ).order_by("day")
    grouped_by_day = {row["day"]: row for row in grouped}
    days = [first + timedelta(days=offset) for offset in range(int(period))]
    daily = [
        {"day": day, **grouped_by_day.get(day, {"placed": 0, "issued": 0})}
        for day in days
    ]

    ranking = list(sold_items.values("pizza_id", "pizza__name").annotate(
        quantity=Sum("quantity"),
    ).order_by("-quantity", "pizza__name", "pizza_id")[:5])
    by_point = orders.values("pickup_point_id", "pickup_point__name").annotate(
        placed=Count("pk"),
        issued=Count("pk", filter=completed),
    ).order_by("-issued", "pickup_point__name")

    return render(request, "shop/analytics/dashboard.html", {
        "period": period,
        "periods": PERIODS.items(),
        "points": points,
        "selected_point": selected_point,
        "point_id": point_id if selected_point else "",
        "first": first,
        "today": today,
        "stats": stats,
        "revenue": revenue,
        "average": average,
        "daily": daily,
        "ranking": ranking,
        "by_point": by_point,
        "chart_data": {
            "dates": [dateformat.format(row["day"], "d.m") for row in daily],
            "placed": [row["placed"] for row in daily],
            "issued": [row["issued"] for row in daily],
            "pizzas": [row["pizza__name"] for row in ranking],
            "quantities": [row["quantity"] for row in ranking],
        },
    })
