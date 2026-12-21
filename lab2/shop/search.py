from django.db import models
from django.db.models import Q


def normalize_search_text(value):
    return value.casefold().replace("ё", "е") if value is not None else None


def install_sqlite_search(sender, connection, **kwargs):
    if connection.vendor == "sqlite":
        connection.connection.create_function(
            "pizza_search_text", 1, normalize_search_text, deterministic=True,
        )


class SearchText(models.Func):
    function = "pizza_search_text"
    output_field = models.TextField()


def search_menu(queryset, query):
    if not query:
        return queryset
    queryset = queryset.alias(
        searchable_name=SearchText("name"),
        searchable_ingredients=SearchText("ingredients"),
        searchable_category=SearchText("category__name"),
    )
    for word in normalize_search_text(query).split():
        queryset = queryset.filter(
            Q(searchable_name__contains=word)
            | Q(searchable_ingredients__contains=word)
            | Q(searchable_category__contains=word)
        )
    return queryset
