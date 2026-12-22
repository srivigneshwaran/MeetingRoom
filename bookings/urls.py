from django.urls import path

from .views import (
    BookingCancelView,
    BookingListCreateView,
    FreeSlotListView,
    RoomListView,
    RootView,
    ui_view,
)

urlpatterns = [
    path("", ui_view, name="booking-ui"),
    path("ui/", ui_view, name="booking-ui-alias"),
    path("api/", RootView.as_view(), name="api-root"),
    path("rooms/", RoomListView.as_view(), name="room-list"),
    path("slots/free/", FreeSlotListView.as_view(), name="free-slot-list"),
    path("bookings/", BookingListCreateView.as_view(), name="booking-list-create"),
    path("bookings/<int:booking_id>/", BookingCancelView.as_view(), name="booking-cancel"),
]
