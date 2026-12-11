# Gather — Event Ticket Booking

Gather is a single-page event ticket booking application built with Flask, MySQL, HTML, CSS, JavaScript, and Bootstrap. The Flask server serves the interface and JSON API from one origin. MySQL stores users, events, and booking history; JWT access tokens protect booking and administrator actions.

## Features

- Customer registration and login with hashed passwords and JWT authentication.
- Search upcoming events by name, venue, category, date range, and ticket price.
- Administrator event creation, editing, deletion, and seat inventory management.
- Transactional ticket booking, booking history, and cancellation with inventory restoration.
- Input validation for event data, ticket counts, duplicate event codes, event dates, and prices.
- Responsive interface for desktop and mobile browsers.

## Requirements

- Python 3.10 or later.
- MySQL 8.0 or a compatible MySQL server.
- For the production-style Gunicorn command: Linux or WSL. Gunicorn does not run natively on Windows; use Waitress on native Windows.

## Local setup

1. Create a MySQL database and user, and grant the user access to the database. Example:

   ```sql
   CREATE DATABASE event_booking CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'event_app'@'localhost' IDENTIFIED BY 'use-a-strong-password';
   GRANT ALL PRIVILEGES ON event_booking.* TO 'event_app'@'localhost';
   ```

2. Copy `.env.example` to `.env` (a blank `.env` is included for this workspace) and enter your MySQL credentials. Replace both secret placeholders with different, random values of at least 32 characters. Keep `.env` private; it is excluded from Git.

   ```powershell
   Copy-Item .env.example .env
   ```

   Required settings are `SECRET_KEY`, `JWT_SECRET_KEY`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, and `MYSQL_PASSWORD`. Alternatively, set a SQLAlchemy `DATABASE_URL` using the `mysql+pymysql://` driver.

3. Create and activate a virtual environment, then install dependencies:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements-dev.txt
   ```

4. Create the database tables and an administrator account:

   ```powershell
   flask --app wsgi init-db
   flask --app wsgi create-admin
   ```

   The `create-admin` command prompts for the administrator name, email, and password without placing the password in shell history. Public registrations always receive the regular-user role.

5. Run the application on native Windows:

   ```powershell
   python -c "from waitress import serve; from wsgi import app; serve(app, host='127.0.0.1', port=8000)"
   ```

   Open [http://127.0.0.1:8000](http://127.0.0.1:8000). For Gunicorn on Linux or WSL, use:

   ```bash
   gunicorn --workers 2 --bind 0.0.0.0:8000 wsgi:app
   ```

   The browser UI and API are served by the same Flask process. Bootstrap's stylesheet and JavaScript are loaded from jsDelivr, so a browser needs internet access to load those assets.

## API overview

All request and response bodies use JSON. Event timestamps use ISO 8601 and are normalized to UTC. Booking and administrator routes require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Public | Register a regular user |
| `POST` | `/api/auth/login` | Public | Login and receive an access token |
| `GET` | `/api/events` | Public | List upcoming events |
| `GET` | `/api/events/search` | Public | Search/filter upcoming events |
| `POST` | `/api/events` | Admin | Create an event |
| `PUT` | `/api/events/<id>` | Admin | Update an event |
| `DELETE` | `/api/events/<id>` | Admin | Delete an event with no booking history |
| `POST` | `/api/events/<id>/book` | User | Book `{ "tickets": 2 }` |
| `POST` | `/api/events/<id>/add-seats` | Admin | Add `{ "seats": 50 }` |
| `GET` | `/api/bookings/me` | User | List the signed-in user's bookings |
| `POST` | `/api/bookings/<id>/cancel` | Booking owner | Cancel before the event starts |

Search query parameters: `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, and `max_price`. Valid categories are `concert`, `conference`, `sports`, and `theatre`.

## Tests and test report

The automated API tests use an isolated SQLite database for speed and do not replace the required MySQL database in the running application.

```powershell
python -m pytest -q
```

Test report: **19 passed**. Coverage includes authentication and role assignment, strong signing-key configuration, admin-only event creation, event search, unique event codes during creation and update, seat management, booking count validation and inventory, totals, past-event rejection, booking ownership, and cancellation timing/inventory restoration. Re-run the command after changes to produce the current report.

## Screenshots

The interface is responsive. These screenshots use example event data:

![Gather event discovery page](screenshots/events-dashboard.png)

![Gather event listings and search filters](screenshots/events-listing.png)

## My AI Usage

- **Tool:** GitHub Copilot, accessed as an AI assistant using Copilot SDK in VS Code.
- **How it was used:** Helped structure the Flask application, draft API and UI code, create behavior-focused tests before backend implementation, and review test failures during iteration.
- **Reflection:** AI assistance accelerated initial scaffolding and surfaced useful edge cases, but generated code still required review and executable tests. The SQLite test suite validates application behavior independently; production persistence remains MySQL. The Windows/Gunicorn platform limitation was handled by documenting Waitress for native Windows and Gunicorn for Linux/WSL.

## AI conversation history

Assessment instructions request complete, unedited AI conversation exports in `prompts/`. Add the exact export for each assessment session there before submission. This workspace does not contain a native conversation-export file, so a manually reconstructed or summarized transcript is intentionally not presented as an exact export.
