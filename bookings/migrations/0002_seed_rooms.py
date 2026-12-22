from django.db import migrations


def seed_rooms(apps, schema_editor) -> None:
    Room = apps.get_model("bookings", "Room")
    rooms = [
        {"id": 1, "name": "Room A", "capacity": 4},
        {"id": 2, "name": "Room B", "capacity": 8},
        {"id": 3, "name": "Room C", "capacity": 12},
    ]
    for room in rooms:
        Room.objects.get_or_create(
            id=room["id"],
            defaults={"name": room["name"], "capacity": room["capacity"]},
        )


def unseed_rooms(apps, schema_editor) -> None:
    Room = apps.get_model("bookings", "Room")
    Room.objects.filter(id__in=[1, 2, 3]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("bookings", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_rooms, reverse_code=unseed_rooms),
    ]
