# Events — Event Ticket Booking

Events is a single-page event ticket booking application built with Flask, MySQL, HTML, CSS, JavaScript, and Bootstrap. The Flask server serves the interface and JSON API from one origin. MySQL stores users, events, and booking history; JWT access tokens protect booking and administrator actions.

## Features

- Customer registration and login with hashed passwords and JWT authentication.
- Search upcoming events by name, venue, category, date range, and ticket price.
- Ticket prices and booking values are displayed in Indian rupees (INR).
- Administrator event creation, editing, deletion, and seat inventory management.
- User profile with editable name, email, phone number, date of birth, and booking history.
- Admin-only business dashboard with active bookings, event performance, confirmed ticket value, and cancellation totals.
- Admin booking values are based on confirmed reservations; the application does not process payments.
- Careers and CEO pages, with a persistent admin inbox for submitted messages and optional email notifications through server-configured SMTP.
- Twenty optional demo events across concerts, conferences, sports, and theatre, each with a ticket price and seat inventory.
- Transactional ticket booking, booking history, and cancellation with inventory restoration.
- Input validation for event data, ticket counts, duplicate event codes, event dates, and prices.
- Responsive interface for desktop and mobile browsers.

### Event photo credits

Event cards use locally stored, resized WebP photos from Pexels, so event imagery does not require a runtime image-CDN request. Five different images are available for each category, and the current 20 demo events each receive a distinct photo. Pexels' license allows free use without required attribution:

- [Concert photos](https://www.pexels.com/search/concert/): `4218027`, `7081216`, `30215324`, `12657546`, `7513442`
- [Conference photos](https://www.pexels.com/search/conference/): `38041486`, `9275222`, `15141543`, `15141536`, `6949865`
- [Sports photos](https://www.pexels.com/search/cricket/): `28758998`, `37169819`, `15862398`, `38116744`, `31403621`
- [Theatre photos](https://www.pexels.com/search/theatre%20performance/): `12165875`, `6896181`, `14917328`, `12327992`, `39591668`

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

   Required settings are `SECRET_KEY`, `JWT_SECRET_KEY`, `ADMIN_ACCESS_CODE`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, and `MYSQL_PASSWORD`. The Admin sign-in uses the access code as an additional check alongside the administrator's database email and password; keep it in `.env`, never in frontend code. Alternatively, set a SQLAlchemy `DATABASE_URL` using the `mysql+pymysql://` driver.

   Careers messages are always saved to the protected admin inbox. To also email a notification, set `SMTP_USERNAME`, `SMTP_PASSWORD`, and optionally `SMTP_FROM` in `.env`. For Gmail, use an app password rather than your regular account password. The recipient defaults to the CEO contact address configured by `CEO_CONTACT_EMAIL`.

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
   flask --app wsgi seed-demo-events
   ```

   The `init-db` command is safe to rerun; rerun it after an application update that adds tables. The `create-admin` command prompts for the administrator name, email, and password without placing the password in shell history. Administrators sign in from the Admin tab using those credentials and `ADMIN_ACCESS_CODE`. The optional `seed-demo-events` command adds twenty upcoming events across Bengaluru, Mumbai, Chennai, Tumkur, Tiptur, Mangalore, and Mysore, with ticket prices in INR. Rerunning it refreshes demo event names, venues, and prices while preserving dates, seat inventory, and booking records. Public registrations always receive the regular-user role.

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

All request and response bodies use JSON. Event timestamps use ISO 8601 and are normalized to UTC. Protected user and administrator routes require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | Public | Register a regular user |
| `POST` | `/api/auth/login` | Public | Regular-user login |
| `POST` | `/api/auth/admin-login` | Admin | Login with administrator email, password, and the server-side access code |
| `POST` | `/api/contact/careers` | Public | Validate and save a careers message; email the CEO when SMTP is configured |
| `GET` | `/api/events` | Public | List upcoming events |
| `GET` | `/api/events/search` | Public | Search/filter upcoming events |
| `POST` | `/api/events` | Admin | Create an event |
| `PUT` | `/api/events/<id>` | Admin | Update an event |
| `DELETE` | `/api/events/<id>` | Admin | Delete an event with no booking history |
| `POST` | `/api/events/<id>/book` | User | Book `{ "tickets": 2 }` |
| `POST` | `/api/events/<id>/add-seats` | Admin | Add `{ "seats": 50 }` |
| `GET` | `/api/bookings/me` | User | List the signed-in user's bookings |
| `POST` | `/api/bookings/<id>/cancel` | Booking owner | Cancel before the event starts |
| `GET` | `/api/users/me` | User | Read the signed-in user's profile |
| `PATCH` | `/api/users/me` | User | Update the signed-in user's profile |
| `GET` | `/api/admin/dashboard` | Admin | Read booking, event, transaction, and booking-value metrics |
| `GET` | `/api/admin/events` | Admin | List all events for administration, including past events |
| `GET` | `/api/admin/messages` | Admin | Read messages submitted through the Careers page |
| `DELETE` | `/api/admin/messages/<id>` | Admin | Permanently delete a careers message after reading it |

Search query parameters: `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, and `max_price`. Valid categories are `concert`, `conference`, `sports`, and `theatre`.

## Tests and test report

The automated API tests use an isolated SQLite database for speed and do not replace the required MySQL database in the running application.

```powershell
python -m pytest -q
```

Test report: **36 passed**. Coverage includes authentication and role assignment, admin-code verification and role protection, strong signing-key configuration, admin-only event creation and analytics, administrator event inventory access, event search, unique event codes during creation and update, seat management, booking count validation and inventory, totals, past-event rejection, booking ownership, cancellation timing/inventory restoration, profile access and updates, duplicate email handling, future birth-date rejection, careers-message validation and optional SMTP delivery, message retention when email is unavailable, admin-only inbox access and deletion, and idempotent demo-event seeding. Re-run the command after changes to produce the current report.

## Screenshots

The interface is responsive. These screenshots use example event data:

![Events event discovery page](screenshots/events-dashboard.png)

![Events event listings and search filters](screenshots/events-listing.png)

## My AI Usage

- **Tool:** GitHub Copilot, accessed as an AI assistant using Copilot SDK in VS Code.
- **How it was used:** Helped structure the Flask application, draft API and UI code, create behavior-focused tests before backend implementation, and review test failures during iteration.
- **Reflection:** AI assistance accelerated initial scaffolding and surfaced useful edge cases, but generated code still required review and executable tests. The SQLite test suite validates application behavior independently; production persistence remains MySQL. The Windows/Gunicorn platform limitation was handled by documenting Waitress for native Windows and Gunicorn for Linux/WSL.

## AI conversation history

Assessment instructions request complete, unedited AI conversation exports in `prompts/`. Add the exact export for each assessment session there before submission. This workspace does not contain a native conversation-export file, so a manually reconstructed or summarized transcript is intentionally not presented as an exact export.
