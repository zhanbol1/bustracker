from django.db.models import Count
from django.shortcuts import render

from ..models import MarkCategory
from ..templatetags.transit_ui import category_style, icon


def map_view(request):
    categories = MarkCategory.objects.annotate(mark_count=Count("marks"))
    # the map draws its markers in JS; give it the same icons and category colours as the pages
    styles = {}
    for c in categories:
        st = category_style(c)
        styles[c.name] = {"color": st["color"], "svg": str(icon(st["icon"])) if st["icon"] else None}
    return render(request, "transit/map.html", {
        "categories": categories,
        "map_ui": {"categories": styles, "bus": str(icon("bus")), "locate": str(icon("locate"))},
    })
