from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

OPERATING_START_HOUR = 9   # 09:00
OPERATING_END_HOUR = 18    # 18:00 (last 1-hour slot starts at 17:00)


class Room(models.Model):
    name = models.CharField(max_length=100, unique=True)
    capacity = models.PositiveIntegerField()

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.name


class Booking(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="bookings")
    booking_date = models.DateField()
    start_hour = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(OPERATING_START_HOUR),
            MaxValueValidator(OPERATING_END_HOUR - 1),
        ]
    )
    booked_by = models.CharField(max_length=100)
    title = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["booking_date", "start_hour", "room_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["room", "booking_date", "start_hour"],
                name="unique_room_date_hour",
            )
        ]

    @property
    def end_hour(self) -> int:
        return self.start_hour + 1

    @property
    def time_range(self) -> str:
        return f"{self.start_hour:02d}:00-{self.end_hour:02d}:00"

    def __str__(self) -> str:
        return f"{self.room.name} | {self.booking_date} {self.time_range} ({self.booked_by})"
