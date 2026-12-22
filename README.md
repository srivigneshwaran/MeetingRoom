# Meeting Room Booking API (Django + DRF)

A Python REST API built with **Django**, **Django REST Framework (DRF)**, and **SQLite** to book **3 meeting rooms** (`Room A`, `Room B`, `Room C`) in **1-hour slots** (`09:00` to `18:00`, i.e., `start_hour` 9 through 17).

Double-booking the same room, date, and hour is prevented at both the API and database levels via a `UniqueConstraint(fields=["room", "booking_date", "start_hour"])`.

## Setup & Run

1. **Activate the virtual environment**:
   - Windows (PowerShell):
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
   - macOS / Linux:
     ```bash
     source venv/bin/activate
     ```

2. **Install dependencies** (if not already installed):
   ```bash
   pip install -r requirements.txt
   ```

3. **Run database migrations** (creates `db.sqlite3` and seeds the 3 meeting rooms):
   ```bash
   python manage.py migrate
   ```

4. **Start the development server**:
   ```bash
   python manage.py runserver
   ```
   - Open `http://127.0.0.1:8000/` for the web UI.
   - Open `http://127.0.0.1:8000/api/` for the DRF Browsable API overview.

## Endpoints

- `GET /` — Booking web UI.
- `GET /api/` — API overview with endpoint links.
- `GET /rooms/` — List the 3 meeting rooms.
- `GET /slots/free/?date=YYYY-MM-DD&room_id=1` — List free 1-hour slots (`date` defaults to today; `room_id` is optional).
- `GET /bookings/?date=YYYY-MM-DD&room_id=1` — List existing bookings (optional filters).
- `POST /bookings/` — Book a 1-hour slot (`201 Created`, or `409 Conflict` if already booked).
  ```json
  {
    "room_id": 1,
    "date": "2026-12-22",
    "start_hour": 10,
    "booked_by": "Alice",
    "title": "Sprint Planning"
  }
  ```
- `DELETE /bookings/{booking_id}/` — Cancel a booking and free the slot.

## Run Tests

```bash
python manage.py test -v 2
```

## Deploy to Render (with PostgreSQL)

This repository includes a [`render.yaml`](render.yaml) Blueprint configured for a **Render Web Service** + **Render PostgreSQL** database.

1. Push this project to a GitHub repository.
2. In the [Render Dashboard](https://dashboard.render.com/), click **New +** &rarr; **Blueprint**, connect your repo, and apply `render.yaml`.
   - Render will automatically provision `meeting-room-db` (PostgreSQL), set `DATABASE_URL` and `SECRET_KEY`, run `collectstatic` + `migrate` (which seeds the 3 rooms), and start `gunicorn`.
3. Once deployed, open `https://<your-app>.onrender.com/` for the booking UI or `https://<your-app>.onrender.com/api/` for the API overview.
