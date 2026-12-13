# Events — Event Ticket Booking

Events is a single-page event ticket booking application with a Java 17 and Spring Boot REST backend, MySQL persistence, and an HTML, CSS, and JavaScript frontend. The Spring application serves the interface and JSON API from one origin. JWT access tokens protect booking and administrator actions.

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
- Existing MySQL records are reused; legacy password hashes are upgraded after successful login, and previously issued ticket codes remain verifiable.
- Input validation for event data, ticket counts, duplicate event codes, event dates, and prices.
- Responsive interface for desktop and mobile browsers.

### Event photo credits

Event cards use locally stored, resized WebP photos from Pexels, so event imagery does not require a runtime image-CDN request. Five different images are available for each category, and the current 20 demo events each receive a distinct photo. Pexels' license allows free use without required attribution:

- [Concert photos](https://www.pexels.com/search/concert/): `4218027`, `7081216`, `30215324`, `12657546`, `7513442`
- [Conference photos](https://www.pexels.com/search/conference/): `38041486`, `9275222`, `15141543`, `15141536`, `6949865`
- [Sports photos](https://www.pexels.com/search/cricket/): `28758998`, `37169819`, `15862398`, `38116744`, `31403621`
- [Theatre photos](https://www.pexels.com/search/theatre%20performance/): `12165875`, `6896181`, `14917328`, `12327992`, `39591668`

## Requirements and local setup

- Java 17 or later, Maven 3.8+, and MySQL 8.0 or a compatible MySQL server.
- Create the MySQL database and application user:

  ```sql
  CREATE DATABASE event_booking CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
  CREATE USER 'event_app'@'localhost' IDENTIFIED BY 'use-a-strong-password';
  GRANT ALL PRIVILEGES ON event_booking.* TO 'event_app'@'localhost';
  ```

- The Java backend uses the existing table names and runs Hibernate schema updates at startup. Back up an existing database before the first Java run.
- Copy `.env.example` to `.env` only if `.env` does not already exist. Set `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, and `MYSQL_PASSWORD`. Set different random values of at least 32 characters for `SECRET_KEY` and `JWT_SECRET_KEY`, and set a private `ADMIN_ACCESS_CODE`. Keep `.env` private. Spring reads this file when started from the `backend` directory. You may instead provide these values as environment variables. `SPRING_DATASOURCE_URL` can override the default JDBC URL.
- To optionally email saved Careers messages, set `SMTP_USERNAME`, `SMTP_PASSWORD`, and optionally `SMTP_FROM` and `CEO_CONTACT_EMAIL`. Use a mail-provider app password when applicable.
- In PowerShell, from the repository root, initialize the tables and optionally seed demo events:

  ```powershell
  Set-Location backend
  mvn spring-boot:run "-Dspring-boot.run.arguments=--seed-demo-events"
  ```

  Spring JPA creates/updates tables at startup. Stop the process after the seed confirmation. Create an administrator from a terminal; the password is entered securely and not placed in shell history:

  ```powershell
  mvn spring-boot:run "-Dspring-boot.run.arguments=--create-admin"
  ```

  Stop the process after the administrator is created, then start the application normally:

  ```powershell
  mvn spring-boot:run
  ```

  Open [http://localhost:8000](http://localhost:8000). The app serves the UI, static assets, and REST endpoints from the same origin. The UI loads Bootstrap assets from jsDelivr and needs internet access for those assets.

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
| `GET` | `/api/admin/bookings` | Admin | List bookings with customer and event details |
| `POST` | `/api/admin/tickets/verify` | Admin | Verify a signed ticket code |
| `GET` | `/api/admin/messages` | Admin | Read messages submitted through the Careers page |
| `DELETE` | `/api/admin/messages/<id>` | Admin | Permanently delete a careers message after reading it |
| `GET` | `/api/tickets/<code>/qr.svg` | Public | Render a valid ticket QR code |
| `GET` | `/api/tickets/<code>/download.svg` | Public | Download a valid ticket QR code |

Search query parameters: `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, and `max_price`. Valid categories are `concert`, `conference`, `sports`, and `theatre`.

## Build and tests

Build and test the Java backend from `backend`:

```powershell
mvn test
mvn package
```

## Screenshots

The interface is responsive. These screenshots use example event data:

![Events event discovery page](screenshots/events-dashboard.png)

![Events event listings and search filters](screenshots/events-listing.png)

## My AI Usage

- **Tool:** GitHub Copilot, accessed as an AI assistant using Copilot SDK in VS Code.
- **How it was used:** Helped structure the application, draft API and UI code, create behavior-focused tests, and review test failures during iteration.
- **Reflection:** AI assistance accelerated initial scaffolding and surfaced useful edge cases, but generated code still required review and executable tests. Production persistence uses MySQL.

## AI conversation history

Assessment instructions request complete, unedited AI conversation exports in `prompts/`. Add the exact export for each assessment session there before submission. This workspace does not contain a native conversation-export file, so a manually reconstructed or summarized transcript is intentionally not presented as an exact export.
