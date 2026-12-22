from datetime import date

from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import OPERATING_END_HOUR, OPERATING_START_HOUR, Booking, Room
from .serializers import BookingSerializer, RoomSerializer, SlotSerializer


def ui_view(request: HttpRequest) -> HttpResponse:
    return render(request, "bookings/index.html")


class RootView(APIView):
    def get(self, request: Request) -> Response:
        return Response(
            {
                "message": "Meeting Room Booking API (Django + DRF) is running",
                "ui": "/ui/",
                "endpoints": {
                    "rooms": "/rooms/",
                    "free_slots": "/slots/free/",
                    "bookings": "/bookings/",
                },
            }
        )


class RoomListView(APIView):
    def get(self, request: Request) -> Response:
        rooms = Room.objects.all()
        serializer = RoomSerializer(rooms, many=True)
        return Response(serializer.data)


class FreeSlotListView(APIView):
    def get(self, request: Request) -> Response:
        date_param = request.query_params.get("date")
        if date_param:
            slot_date = parse_date(date_param)
            if slot_date is None:
                return Response(
                    {"detail": "Invalid date format. Use YYYY-MM-DD."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            slot_date = date.today()

        room_id_param = request.query_params.get("room_id")
        if room_id_param is not None:
            try:
                room_id = int(room_id_param)
            except ValueError:
                return Response(
                    {"detail": "room_id must be an integer."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            rooms = list(Room.objects.filter(id=room_id))
            if not rooms:
                return Response(
                    {"detail": f"Room {room_id} not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            booked_rows = Booking.objects.filter(
                booking_date=slot_date, room_id=room_id
            ).values_list("room_id", "start_hour")
        else:
            rooms = list(Room.objects.all())
            booked_rows = Booking.objects.filter(
                booking_date=slot_date
            ).values_list("room_id", "start_hour")

        booked_set = set(booked_rows)
        free_slots = []
        for room in rooms:
            for hour in range(OPERATING_START_HOUR, OPERATING_END_HOUR):
                if (room.id, hour) not in booked_set:
                    free_slots.append(
                        {
                            "room_id": room.id,
                            "room_name": room.name,
                            "date": slot_date,
                            "start_hour": hour,
                            "end_hour": hour + 1,
                            "time_range": f"{hour:02d}:00-{hour + 1:02d}:00",
                        }
                    )

        serializer = SlotSerializer(free_slots, many=True)
        return Response(serializer.data)


class BookingListCreateView(APIView):
    def get(self, request: Request) -> Response:
        bookings = Booking.objects.select_related("room").all()

        date_param = request.query_params.get("date")
        if date_param:
            booking_date = parse_date(date_param)
            if booking_date is None:
                return Response(
                    {"detail": "Invalid date format. Use YYYY-MM-DD."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            bookings = bookings.filter(booking_date=booking_date)

        room_id_param = request.query_params.get("room_id")
        if room_id_param is not None:
            try:
                room_id = int(room_id_param)
            except ValueError:
                return Response(
                    {"detail": "room_id must be an integer."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            bookings = bookings.filter(room_id=room_id)

        serializer = BookingSerializer(bookings, many=True)
        return Response(serializer.data)

    def post(self, request: Request) -> Response:
        serializer = BookingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        room = Room.objects.filter(id=validated["room_id"]).first()
        if room is None:
            return Response(
                {"detail": f"Room {validated['room_id']} not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            with transaction.atomic():
                booking = Booking.objects.create(
                    room=room,
                    booking_date=validated["booking_date"],
                    start_hour=validated["start_hour"],
                    booked_by=validated["booked_by"],
                    title=validated.get("title", ""),
                )
        except IntegrityError:
            start_hour = validated["start_hour"]
            time_range = f"{start_hour:02d}:00-{start_hour + 1:02d}:00"
            return Response(
                {
                    "detail": (
                        f"Slot {time_range} on {validated['booking_date'].isoformat()} "
                        f"for {room.name} is already booked."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


class BookingCancelView(APIView):
    def delete(self, request: Request, booking_id: int) -> Response:
        deleted_count, _ = Booking.objects.filter(id=booking_id).delete()
        if deleted_count == 0:
            return Response(
                {"detail": f"Booking {booking_id} not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {"message": "Booking cancelled", "booking_id": booking_id},
            status=status.HTTP_200_OK,
        )
