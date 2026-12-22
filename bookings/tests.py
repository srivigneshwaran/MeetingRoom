from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase


class MeetingRoomAPITests(APITestCase):
    def setUp(self) -> None:
        self.test_date = (timezone.localdate() + timedelta(days=1)).isoformat()
    def test_root_endpoint_serves_ui(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Meeting Room Booking")

    def test_api_overview_endpoint(self) -> None:
        response = self.client.get("/api/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("endpoints", response.data)

    def test_ui_page_renders(self) -> None:
        response = self.client.get("/ui/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Meeting Room Booking")

    def test_list_three_rooms(self) -> None:
        response = self.client.get("/rooms/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)
        self.assertEqual([r["name"] for r in response.data], ["Room A", "Room B", "Room C"])

    def test_list_free_slots_for_date_and_room(self) -> None:
        # 9 slots per room (09:00-18:00), 3 rooms = 27 slots total
        response = self.client.get("/slots/free/", {"date": self.test_date})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 27)

        room_resp = self.client.get("/slots/free/", {"date": self.test_date, "room_id": 1})
        self.assertEqual(room_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(room_resp.data), 9)
        self.assertEqual(room_resp.data[0]["time_range"], "09:00-10:00")
        self.assertEqual(room_resp.data[-1]["time_range"], "17:00-18:00")

    def test_book_slot_and_prevent_double_booking(self) -> None:
        payload = {
            "room_id": 1,
            "date": self.test_date,
            "start_hour": 10,
            "booked_by": "Alice",
            "title": "Sprint Planning",
        }
        create_resp = self.client.post("/bookings/", payload, format="json")
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_resp.data["room_id"], 1)
        self.assertEqual(create_resp.data["time_range"], "10:00-11:00")
        self.assertEqual(create_resp.data["booked_by"], "Alice")

        # Free slots for room 1 should now exclude 10:00-11:00
        free_resp = self.client.get("/slots/free/", {"date": self.test_date, "room_id": 1})
        self.assertEqual(free_resp.status_code, status.HTTP_200_OK)
        free_hours = [s["start_hour"] for s in free_resp.data]
        self.assertNotIn(10, free_hours)
        self.assertEqual(len(free_hours), 8)

        # Booking the exact same slot again must fail with 409 Conflict
        dup_resp = self.client.post(
            "/bookings/",
            {
                "room_id": 1,
                "date": self.test_date,
                "start_hour": 10,
                "booked_by": "Bob",
            },
            format="json",
        )
        self.assertEqual(dup_resp.status_code, status.HTTP_409_CONFLICT)

        # Same date and hour in a different room (room 2) should succeed
        other_room_resp = self.client.post(
            "/bookings/",
            {
                "room_id": 2,
                "date": self.test_date,
                "start_hour": 10,
                "booked_by": "Bob",
            },
            format="json",
        )
        self.assertEqual(other_room_resp.status_code, status.HTTP_201_CREATED)

    def test_cancel_booking_frees_slot(self) -> None:
        payload = {
            "room_id": 3,
            "date": self.test_date,
            "start_hour": 14,
            "booked_by": "Charlie",
        }
        create_resp = self.client.post("/bookings/", payload, format="json")
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        booking_id = create_resp.data["id"]

        cancel_resp = self.client.delete(f"/bookings/{booking_id}/")
        self.assertEqual(cancel_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel_resp.data["booking_id"], booking_id)

        # Cancelling again returns 404
        cancel_again = self.client.delete(f"/bookings/{booking_id}/")
        self.assertEqual(cancel_again.status_code, status.HTTP_404_NOT_FOUND)

        # Slot is free again and can be re-booked
        rebook_resp = self.client.post("/bookings/", payload, format="json")
        self.assertEqual(rebook_resp.status_code, status.HTTP_201_CREATED)

    def test_invalid_room_and_invalid_hour(self) -> None:
        bad_room = self.client.post(
            "/bookings/",
            {
                "room_id": 99,
                "date": self.test_date,
                "start_hour": 10,
                "booked_by": "Alice",
            },
            format="json",
        )
        self.assertEqual(bad_room.status_code, status.HTTP_404_NOT_FOUND)

        bad_hour = self.client.post(
            "/bookings/",
            {
                "room_id": 1,
                "date": self.test_date,
                "start_hour": 20,
                "booked_by": "Alice",
            },
            format="json",
        )
        self.assertEqual(bad_hour.status_code, status.HTTP_400_BAD_REQUEST)

    def test_past_date_booking_rejected(self) -> None:
        yesterday = (timezone.localdate() - timedelta(days=1)).isoformat()
        resp = self.client.post(
            "/bookings/",
            {
                "room_id": 1,
                "date": yesterday,
                "start_hour": 10,
                "booked_by": "Alice",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
