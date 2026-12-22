from django.utils import timezone
from rest_framework import serializers

from .models import OPERATING_END_HOUR, OPERATING_START_HOUR, Booking, Room


class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ["id", "name", "capacity"]


class SlotSerializer(serializers.Serializer):
    room_id = serializers.IntegerField()
    room_name = serializers.CharField()
    date = serializers.DateField()
    start_hour = serializers.IntegerField()
    end_hour = serializers.IntegerField()
    time_range = serializers.CharField()


class BookingSerializer(serializers.ModelSerializer):
    room_id = serializers.IntegerField()
    room_name = serializers.CharField(source="room.name", read_only=True)
    date = serializers.DateField(source="booking_date")
    end_hour = serializers.IntegerField(read_only=True)
    time_range = serializers.CharField(read_only=True)
    title = serializers.CharField(required=False, allow_blank=True, default="", max_length=200)

    class Meta:
        model = Booking
        fields = [
            "id",
            "room_id",
            "room_name",
            "date",
            "start_hour",
            "end_hour",
            "time_range",
            "booked_by",
            "title",
            "created_at",
        ]
        read_only_fields = ["id", "room_name", "end_hour", "time_range", "created_at"]

    def validate_date(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError("Booking date cannot be in the past.")
        return value

    def validate_start_hour(self, value: int) -> int:
        if not (OPERATING_START_HOUR <= value < OPERATING_END_HOUR):
            raise serializers.ValidationError(
                f"start_hour must be between {OPERATING_START_HOUR} and {OPERATING_END_HOUR - 1}."
            )
        return value

    def validate_booked_by(self, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise serializers.ValidationError("booked_by must not be blank.")
        return stripped

    def validate_title(self, value: str) -> str:
        return value.strip()
