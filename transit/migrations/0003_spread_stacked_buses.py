"""Data fix: buses created on one route with the same mock offset were drawn on top of each other.

Spread the buses of such routes evenly along the route (0, 1/n, 2/n, ...). Routes whose buses already
have different offsets are left alone.
"""
from django.db import migrations


def spread_stacked_buses(apps, schema_editor):
    Bus = apps.get_model("transit", "Bus")
    route_ids = Bus.objects.values_list("route_id", flat=True).distinct()
    for route_id in route_ids:
        buses = list(Bus.objects.filter(route_id=route_id).order_by("pk"))
        offsets = [round(b.mock_offset, 6) for b in buses]
        if len(set(offsets)) == len(offsets):
            continue
        for i, bus in enumerate(buses):
            # update() writes the value as is (no model save() logic in between)
            Bus.objects.filter(pk=bus.pk).update(mock_offset=round(i / len(buses), 4))


class Migration(migrations.Migration):

    dependencies = [
        ("transit", "0002_models_v2"),
    ]

    operations = [
        migrations.RunPython(spread_stacked_buses, migrations.RunPython.noop),
    ]
