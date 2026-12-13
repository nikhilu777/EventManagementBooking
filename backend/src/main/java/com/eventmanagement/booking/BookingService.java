package com.eventmanagement.booking;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class BookingService {
    private static final Set<String> CATEGORIES = Set.of("concert", "conference", "sports", "theatre");
    private static final Set<String> EVENT_FIELDS = Set.of(
        "event_code", "name", "venue", "category", "starts_at", "ticket_price", "seats_available"
    );
    private static final Pattern EMAIL = Pattern.compile("[^@\\s]+@[^@\\s]+\\.[^@\\s]+");
    private static final Pattern PHONE = Pattern.compile("[+0-9().\\-\\s]{7,32}");

    private final UserRepository users;
    private final UserProfileRepository profiles;
    private final EventRepository events;
    private final BookingRepository bookings;
    private final ContactMessageRepository messages;
    private final TicketCodeService ticketCodes;
    private final PasswordHasher passwordHasher;
    private final ObjectProvider<JavaMailSender> mailSenderProvider;
    private final String adminAccessCode;
    private final String smtpHost;
    private final String smtpUsername;
    private final String smtpPassword;
    private final String smtpFrom;
    private final String contactRecipient;

    public BookingService(
        UserRepository users,
        UserProfileRepository profiles,
        EventRepository events,
        BookingRepository bookings,
        ContactMessageRepository messages,
        TicketCodeService ticketCodes,
        PasswordHasher passwordHasher,
        ObjectProvider<JavaMailSender> mailSenderProvider,
        @Value("${app.admin.access-code:}") String adminAccessCode,
        @Value("${spring.mail.host:}") String smtpHost,
        @Value("${spring.mail.username:}") String smtpUsername,
        @Value("${spring.mail.password:}") String smtpPassword,
        @Value("${app.contact.from:}") String smtpFrom,
        @Value("${app.contact.recipient:}") String contactRecipient
    ) {
        this.users = users;
        this.profiles = profiles;
        this.events = events;
        this.bookings = bookings;
        this.messages = messages;
        this.ticketCodes = ticketCodes;
        this.passwordHasher = passwordHasher;
        this.mailSenderProvider = mailSenderProvider;
        this.adminAccessCode = adminAccessCode;
        this.smtpHost = smtpHost;
        this.smtpUsername = smtpUsername;
        this.smtpPassword = smtpPassword;
        this.smtpFrom = smtpFrom;
        this.contactRecipient = contactRecipient;
    }

    @Transactional
    public Map<String, Object> register(Map<String, Object> data) {
        String name = requiredString(data, "name");
        String email = string(data.get("email"));
        String password = string(data.get("password"));
        if (name.length() > 120) {
            invalid("name must be 120 characters or fewer.");
        }
        if (email == null || !email.contains("@") || email.length() > 255) {
            invalid("A valid email is required.");
        }
        if (password == null || password.length() < 8) {
            invalid("password must contain at least 8 characters.");
        }
        String normalizedEmail = email.trim().toLowerCase(Locale.ROOT);
        if (users.existsByEmail(normalizedEmail)) {
            conflict("An account with that email already exists.");
        }
        UserEntity user = new UserEntity();
        user.name = name;
        user.email = normalizedEmail;
        user.passwordHash = passwordHasher.encode(password);
        user.role = "user";
        try {
            users.saveAndFlush(user);
        } catch (org.springframework.dao.DataIntegrityViolationException exception) {
            conflict("An account with that email already exists.");
        }
        return map("user", userView(user));
    }

    @Transactional
    public UserEntity authenticate(String email, String password) {
        if (email == null || password == null) {
            invalid("email and password are required.");
        }
        UserEntity user = users.findByEmail(email.trim().toLowerCase(Locale.ROOT)).orElse(null);
        if (user == null || !passwordHasher.matchesAndUpgrade(password, user, users)) {
            unauthorized("Email or password is incorrect.");
        }
        return user;
    }

    @Transactional
    public UserEntity authenticateAdmin(String email, String password, String code) {
        UserEntity user = users.findByEmail(email.trim().toLowerCase(Locale.ROOT)).orElse(null);
        if (user == null || !"admin".equals(user.role)
            || !passwordHasher.matchesAndUpgrade(password, user, users)
            || adminAccessCode.isBlank()
            || !java.security.MessageDigest.isEqual(
                code.trim().getBytes(java.nio.charset.StandardCharsets.UTF_8),
                adminAccessCode.getBytes(java.nio.charset.StandardCharsets.UTF_8)
            )) {
            unauthorized("Administrator email, password, or access code is incorrect.");
        }
        return user;
    }

    @Transactional(readOnly = true)
    public void authorizeUser(int userId) {
        requireUser(userId);
    }

    @Transactional(readOnly = true)
    public void authorizeAdmin(int userId, boolean codeVerified) {
        UserEntity user = requireUser(userId);
        if (!"admin".equals(user.role)) {
            throw new ApiException("forbidden", "Administrator access is required.", HttpStatus.FORBIDDEN);
        }
        if (!codeVerified) {
            throw new ApiException(
                "forbidden",
                "Administrator sign-in with the access code is required.",
                HttpStatus.FORBIDDEN
            );
        }
    }

    @Transactional(readOnly = true)
    public Map<String, Object> userProfile(int userId) {
        return map("user", userView(requireUser(userId)));
    }

    @Transactional
    public Map<String, Object> updateProfile(int userId, Map<String, Object> data) {
        if (data == null || data.isEmpty()) {
            invalid("A non-empty JSON object is required.");
        }
        if (!Set.of("name", "email", "phone_number", "date_of_birth").containsAll(data.keySet())) {
            invalid("Unsupported profile fields were provided.");
        }
        UserEntity user = requireUser(userId);
        UserProfileEntity profile = profiles.findById(userId).orElseGet(() -> new UserProfileEntity(userId));

        if (data.containsKey("name")) {
            String name = string(data.get("name"));
            if (name == null || name.trim().isEmpty() || name.trim().length() > 120) {
                invalid("name must be 1 to 120 characters.");
            }
            user.name = name.trim();
        }
        if (data.containsKey("email")) {
            String email = string(data.get("email"));
            if (email == null || !email.contains("@") || email.trim().length() > 255) {
                invalid("A valid email is required.");
            }
            user.email = email.trim().toLowerCase(Locale.ROOT);
        }
        if (data.containsKey("phone_number")) {
            Object value = data.get("phone_number");
            if (value == null || "".equals(value)) {
                profile.phoneNumber = null;
            } else if (!(value instanceof String phone) || phone.trim().length() > 32
                || !PHONE.matcher(phone.trim()).matches()
                || phone.chars().filter(Character::isDigit).count() < 7) {
                invalid("phone_number must be a valid phone number.");
            } else {
                profile.phoneNumber = phone.trim();
            }
        }
        if (data.containsKey("date_of_birth")) {
            Object value = data.get("date_of_birth");
            if (value == null || "".equals(value)) {
                profile.dateOfBirth = null;
            } else if (!(value instanceof String dateText) || !dateText.matches("\\d{4}-\\d{2}-\\d{2}")) {
                invalid("date_of_birth must use YYYY-MM-DD format.");
            } else {
                try {
                    LocalDate date = LocalDate.parse(dateText);
                    if (date.isAfter(LocalDate.now(ZoneOffset.UTC))) {
                        invalid("date_of_birth cannot be in the future.");
                    }
                    profile.dateOfBirth = date;
                } catch (DateTimeParseException exception) {
                    invalid("date_of_birth must use YYYY-MM-DD format.");
                }
            }
        }
        try {
            profiles.save(profile);
            users.flush();
        } catch (org.springframework.dao.DataIntegrityViolationException exception) {
            conflict("An account with that email already exists.");
        }
        return map("user", userView(user));
    }

    @Transactional(readOnly = true)
    public Map<String, Object> listEvents(Map<String, String> filters) {
        LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);
        String name = filters.getOrDefault("name", "").trim().toLowerCase(Locale.ROOT);
        String venue = filters.getOrDefault("venue", "").trim().toLowerCase(Locale.ROOT);
        String category = filters.getOrDefault("category", "").trim().toLowerCase(Locale.ROOT);
        LocalDateTime dateFrom = parseFilterDate(filters.get("date_from"), "date_from");
        LocalDateTime dateTo = parseFilterDate(filters.get("date_to"), "date_to");
        BigDecimal minPrice = parsePriceFilter(filters.get("min_price"), "min_price");
        BigDecimal maxPrice = parsePriceFilter(filters.get("max_price"), "max_price");
        if (dateFrom != null && dateTo != null && dateFrom.isAfter(dateTo)) {
            invalid("date_from must be earlier than or equal to date_to.");
        }
        if (minPrice != null && maxPrice != null && minPrice.compareTo(maxPrice) > 0) {
            invalid("min_price must be less than or equal to max_price.");
        }
        List<Map<String, Object>> results = events.findAllByOrderByStartsAtAscIdAsc().stream()
            .filter(event -> event.startsAt.isAfter(now))
            .filter(event -> name.isEmpty() || event.name.toLowerCase(Locale.ROOT).contains(name))
            .filter(event -> venue.isEmpty() || event.venue.toLowerCase(Locale.ROOT).contains(venue))
            .filter(event -> category.isEmpty() || event.category.equals(category))
            .filter(event -> dateFrom == null || !event.startsAt.isBefore(dateFrom))
            .filter(event -> dateTo == null || !event.startsAt.isAfter(dateTo))
            .filter(event -> minPrice == null || event.ticketPrice.compareTo(minPrice) >= 0)
            .filter(event -> maxPrice == null || event.ticketPrice.compareTo(maxPrice) <= 0)
            .map(this::eventView)
            .toList();
        return map("events", results);
    }

    @Transactional
    public Map<String, Object> createEvent(Map<String, Object> data) {
        EventEntity event = new EventEntity();
        applyEventData(event, data, false);
        if (events.existsByEventCode(event.eventCode)) {
            conflict("event_code must be unique.");
        }
        try {
            return map("event", eventView(events.saveAndFlush(event)));
        } catch (org.springframework.dao.DataIntegrityViolationException exception) {
            conflict("event_code must be unique.");
        }
        return Map.of();
    }

    @Transactional
    public Map<String, Object> updateEvent(int eventId, Map<String, Object> data) {
        EventEntity event = events.findLockedById(eventId).orElse(null);
        if (event == null) {
            notFound("Event not found.");
        }
        applyEventData(event, data, true);
        EventEntity existingCode = events.findByEventCode(event.eventCode).orElse(null);
        if (existingCode != null && !existingCode.id.equals(eventId)) {
            conflict("event_code must be unique.");
        }
        try {
            return map("event", eventView(events.saveAndFlush(event)));
        } catch (org.springframework.dao.DataIntegrityViolationException exception) {
            conflict("event_code must be unique.");
        }
        return Map.of();
    }

    @Transactional
    public Map<String, Object> deleteEvent(int eventId) {
        EventEntity event = events.findLockedById(eventId).orElse(null);
        if (event == null) {
            notFound("Event not found.");
        }
        if (bookings.existsByEventId(eventId)) {
            conflict("Events with booking history cannot be deleted.");
        }
        events.delete(event);
        return map("message", "Event deleted.");
    }

    @Transactional
    public Map<String, Object> addSeats(int eventId, Object value) {
        EventEntity event = events.findLockedById(eventId).orElse(null);
        if (event == null) {
            notFound("Event not found.");
        }
        int seats = positiveInteger(value, "seats");
        event.seatsAvailable = Math.addExact(event.seatsAvailable, seats);
        return map("event", eventView(event));
    }

    @Transactional
    public Map<String, Object> bookEvent(int userId, int eventId, Object ticketValue) {
        int ticketCount = positiveInteger(ticketValue, "tickets");
        EventEntity event = events.findLockedById(eventId).orElse(null);
        if (event == null) {
            notFound("Event not found.");
        }
        if (!event.startsAt.isAfter(LocalDateTime.now(ZoneOffset.UTC))) {
            conflict("This event has already started.");
        }
        if (ticketCount > event.seatsAvailable) {
            conflict("Only " + event.seatsAvailable + " seats are available.");
        }
        BookingEntity booking = new BookingEntity();
        booking.userId = userId;
        booking.eventId = eventId;
        booking.tickets = ticketCount;
        booking.totalPrice = event.ticketPrice.multiply(BigDecimal.valueOf(ticketCount));
        booking.status = "confirmed";
        event.seatsAvailable -= ticketCount;
        booking = bookings.saveAndFlush(booking);
        return map("booking", bookingView(booking));
    }

    @Transactional(readOnly = true)
    public Map<String, Object> myBookings(int userId) {
        return map("bookings", bookings.findByUserIdOrderByBookedAtDesc(userId).stream()
            .map(this::bookingView).toList());
    }

    @Transactional
    public Map<String, Object> cancelBooking(int userId, int bookingId) {
        BookingEntity booking = bookings.findLockedById(bookingId).orElse(null);
        if (booking == null) {
            notFound("Booking not found.");
        }
        if (!booking.userId.equals(userId)) {
            throw new ApiException("forbidden", "You cannot cancel another user's booking.", HttpStatus.FORBIDDEN);
        }
        if ("cancelled".equals(booking.status)) {
            conflict("This booking has already been cancelled.");
        }
        EventEntity event = events.findLockedById(booking.eventId).orElseThrow();
        if (!event.startsAt.isAfter(LocalDateTime.now(ZoneOffset.UTC))) {
            conflict("Bookings cannot be cancelled after an event starts.");
        }
        booking.status = "cancelled";
        event.seatsAvailable += booking.tickets;
        BigDecimal fee = booking.totalPrice.multiply(new BigDecimal("0.50"))
            .setScale(2, RoundingMode.HALF_UP);
        return map(
            "booking", bookingView(booking),
            "cancellation_fee", fee,
            "estimated_refund_amount", booking.totalPrice.subtract(fee),
            "payment_processed", false
        );
    }

    @Transactional(readOnly = true)
    public BookingEntity bookingForTicket(TicketCodeService.TicketPayload payload) {
        BookingEntity booking = bookings.findById(payload.bookingId()).orElse(null);
        if (booking == null || payload.ticketNumber() > booking.tickets || !"confirmed".equals(booking.status)) {
            notFound("This ticket is not valid.");
        }
        return booking;
    }

    @Transactional(readOnly = true)
    public Map<String, Object> verifyTicket(String ticketCode) {
        TicketCodeService.TicketPayload payload = ticketCodes.read(ticketCode);
        if (payload == null) {
            invalid("Ticket code is invalid.");
        }
        BookingEntity booking = bookings.findById(payload.bookingId()).orElse(null);
        if (booking == null || payload.ticketNumber() > booking.tickets) {
            notFound("Ticket was not found.");
        }
        EventEntity event = events.findById(booking.eventId).orElseThrow();
        UserEntity user = users.findById(booking.userId).orElseThrow();
        boolean valid = "confirmed".equals(booking.status)
            && event.startsAt.isAfter(LocalDateTime.now(ZoneOffset.UTC));
        return map(
            "valid", valid,
            "message", valid ? "Ticket is valid." : "Ticket is cancelled or the event has started.",
            "ticket_number", payload.ticketNumber(),
            "booking_id", booking.id,
            "booking_status", booking.status,
            "event", map(
                "event_code", event.eventCode,
                "name", event.name,
                "venue", event.venue,
                "starts_at", utcString(event.startsAt)
            ),
            "customer", map("name", user.name, "email", user.email)
        );
    }

    @Transactional
    public Map<String, Object> submitContactMessage(Map<String, Object> data) {
        String name = string(data.get("name"));
        String email = string(data.get("email"));
        String body = string(data.get("message"));
        if (name == null || name.trim().isEmpty() || name.trim().length() > 120) {
            invalid("name is required and must be 120 characters or fewer.");
        }
        if (email == null || email.length() > 254 || !EMAIL.matcher(email.trim()).matches()) {
            invalid("A valid email is required.");
        }
        if (body == null || body.trim().isEmpty() || body.trim().length() > 5000) {
            invalid("message is required and must be 5000 characters or fewer.");
        }
        messages.saveAndFlush(new ContactMessageEntity(name.trim(), email.trim(), body.trim()));

        JavaMailSender sender = mailSenderProvider.getIfAvailable();
        if (smtpHost.isBlank() || smtpUsername.isBlank() || smtpPassword.isBlank()
            || smtpFrom.isBlank() || contactRecipient.isBlank() || sender == null) {
            return map("message", "Your message was saved to the admin inbox.", "email_sent", false);
        }
        try {
            SimpleMailMessage mail = new SimpleMailMessage();
            mail.setFrom(smtpFrom);
            mail.setTo(contactRecipient);
            mail.setReplyTo(email.trim());
            mail.setSubject("New message from the Events careers page");
            mail.setText("Name: " + name.trim() + "\nEmail: " + email.trim()
                + "\n\nMessage:\n" + body.trim() + "\n");
            sender.send(mail);
            return map(
                "message", "Your message was saved to the admin inbox and emailed to the CEO.",
                "email_sent", true
            );
        } catch (RuntimeException exception) {
            org.slf4j.LoggerFactory.getLogger(BookingService.class)
                .error("Unable to deliver a Careers page message.", exception);
            return map(
                "message", "Your message was saved to the admin inbox, but the email notification could not be sent.",
                "email_sent", false
            );
        }
    }

    @Transactional(readOnly = true)
    public Map<String, Object> listMessages() {
        return map("messages", messages.findAllByOrderBySubmittedAtDescIdDesc().stream()
            .map(this::messageView).toList());
    }

    @Transactional
    public Map<String, Object> deleteMessage(int messageId) {
        ContactMessageEntity message = messages.findById(messageId).orElse(null);
        if (message == null) {
            notFound("Contact message was not found.");
        }
        messages.delete(message);
        return map("message", "Contact message deleted.");
    }

    @Transactional(readOnly = true)
    public Map<String, Object> listAllEvents() {
        return map("events", events.findAllByOrderByStartsAtAscIdAsc().stream().map(this::eventView).toList());
    }

    @Transactional(readOnly = true)
    public Map<String, Object> listAllBookings() {
        List<Map<String, Object>> results = bookings.findAllByOrderByBookedAtDescIdDesc().stream().map(booking -> {
            UserEntity user = users.findById(booking.userId).orElseThrow();
            return map(
                "id", booking.id,
                "tickets", booking.tickets,
                "total_price", booking.totalPrice,
                "booked_at", utcString(booking.bookedAt),
                "status", booking.status,
                "event", eventView(events.findById(booking.eventId).orElseThrow()),
                "customer", map("id", user.id, "name", user.name, "email", user.email)
            );
        }).toList();
        return map("bookings", results);
    }

    @Transactional(readOnly = true)
    public Map<String, Object> dashboard() {
        LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);
        List<EventEntity> allEvents = events.findAll();
        List<BookingEntity> allBookings = bookings.findAll();
        List<BookingEntity> confirmed = allBookings.stream().filter(b -> "confirmed".equals(b.status)).toList();
        List<BookingEntity> cancelled = allBookings.stream().filter(b -> "cancelled".equals(b.status)).toList();
        long active = confirmed.stream().filter(b -> events.findById(b.eventId)
            .map(event -> event.startsAt.isAfter(now)).orElse(false)).count();
        BigDecimal confirmedValue = sum(confirmed);
        BigDecimal cancelledValue = sum(cancelled);
        Map<Integer, List<BookingEntity>> byEvent = confirmed.stream()
            .collect(Collectors.groupingBy(booking -> booking.eventId));
        List<Map<String, Object>> topEvents = byEvent.entrySet().stream()
            .sorted(Comparator.<Map.Entry<Integer, List<BookingEntity>>, BigDecimal>comparing(entry -> sum(entry.getValue()))
                .reversed()
                .thenComparing(entry -> events.findById(entry.getKey()).orElseThrow().startsAt))
            .limit(5)
            .map(entry -> {
                EventEntity event = events.findById(entry.getKey()).orElseThrow();
                return map(
                    "event_name", event.name,
                    "event_code", event.eventCode,
                    "starts_at", utcString(event.startsAt),
                    "seats_available", event.seatsAvailable,
                    "confirmed_bookings", entry.getValue().size(),
                    "confirmed_tickets", entry.getValue().stream().mapToInt(b -> b.tickets).sum(),
                    "confirmed_booking_value", sum(entry.getValue())
                );
            }).toList();
        List<Map<String, Object>> recent = allBookings.stream()
            .sorted(Comparator.comparing((BookingEntity b) -> b.bookedAt).reversed()
                .thenComparing(b -> b.id, Comparator.reverseOrder()))
            .limit(10)
            .map(booking -> {
                EventEntity event = events.findById(booking.eventId).orElseThrow();
                return map(
                    "id", booking.id,
                    "event_name", event.name,
                    "event_code", event.eventCode,
                    "tickets", booking.tickets,
                    "total_price", booking.totalPrice,
                    "booked_at", utcString(booking.bookedAt),
                    "status", booking.status
                );
            }).toList();
        return map(
            "metrics", map(
                "total_events", allEvents.size(),
                "upcoming_events", allEvents.stream().filter(e -> e.startsAt.isAfter(now)).count(),
                "total_bookings", allBookings.size(),
                "active_bookings", active,
                "confirmed_bookings", confirmed.size(),
                "confirmed_tickets", confirmed.stream().mapToInt(b -> b.tickets).sum(),
                "confirmed_booking_value", confirmedValue,
                "cancelled_bookings", cancelled.size(),
                "cancelled_booking_value", cancelledValue,
                "total_booking_value", confirmedValue.add(cancelledValue)
            ),
            "top_events", topEvents,
            "recent_bookings", recent
        );
    }

    @Transactional
    public String seedDemoEvents() {
        Object[][] demo = {
            {"EVENTS-DEMO-001", "Bengaluru After Dark Music Fest", "Indiranagar Open-Air Stage", "concert", 5, 20, "399.00", 84},
            {"EVENTS-DEMO-002", "Bengaluru Ideas for Tomorrow", "MG Road Innovation Hall", "conference", 6, 18, "299.00", 42},
            {"EVENTS-DEMO-003", "Bengaluru City Lights Run Club", "Cubbon Park Run Grounds", "sports", 7, 19, "199.00", 260},
            {"EVENTS-DEMO-004", "Chennai: A Midsummer Night's Dream", "Marina Arts Theatre", "theatre", 8, 19, "650.00", 75},
            {"EVENTS-DEMO-005", "Mumbai Rooftop Sessions: Golden Hour", "Bandra Skyline Terrace", "concert", 10, 19, "499.00", 46},
            {"EVENTS-DEMO-006", "Mysore Design Futures Summit", "Mysore Convention Pavilion", "conference", 12, 9, "1499.00", 320},
            {"EVENTS-DEMO-007", "Mumbai Courtside: City vs. Metro", "Andheri Sports Arena", "sports", 14, 19, "899.00", 54},
            {"EVENTS-DEMO-008", "Mysore: The Last Encore", "Mysore Rangayana Theatre", "theatre", 16, 20, "799.00", 63},
            {"EVENTS-DEMO-009", "Chennai: The Neon Garden", "OMR Live Music Hall", "concert", 18, 20, "599.00", 210},
            {"EVENTS-DEMO-010", "Tumkur Makers & Builders Meetup", "Tumkur Innovation Hub", "conference", 20, 18, "199.00", 120},
            {"EVENTS-DEMO-011", "Tiptur Sunset Skate Jam", "Tiptur Skate Park", "sports", 22, 17, "149.00", 100},
            {"EVENTS-DEMO-012", "Mangalore Laugh Lines Live", "Mangalore Coastal Comedy House", "theatre", 24, 20, "499.00", 40},
            {"EVENTS-DEMO-013", "Mysore Acoustic Evening", "Mysore Heritage Courtyard", "concert", 26, 19, "249.00", 64},
            {"EVENTS-DEMO-014", "Chennai Creative Exchange", "Adyar Arts Forum", "conference", 28, 10, "349.00", 74},
            {"EVENTS-DEMO-015", "Chennai Sunday League Finals", "Chennai City Football Ground", "sports", 30, 16, "399.00", 500},
            {"EVENTS-DEMO-016", "Tiptur Open Stage: One Night Only", "Tiptur Community Theatre", "theatre", 32, 19, "199.00", 110},
            {"EVENTS-DEMO-017", "Mangalore Vinyl & Vibes", "Mangalore Harbor Social", "concert", 34, 18, "299.00", 92},
            {"EVENTS-DEMO-018", "Bengaluru Future in Motion Forum", "Bengaluru Grand Exchange", "conference", 36, 9, "999.00", 215},
            {"EVENTS-DEMO-019", "Tumkur Night Ride Circuit", "Tumkur Civic Square", "sports", 38, 19, "199.00", 180},
            {"EVENTS-DEMO-020", "Mumbai After Hours: A New Play", "Mumbai Workshop Theatre", "theatre", 40, 20, "699.00", 53}
        };
        LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);
        int added = 0;
        int updated = 0;
        Map<String, EventEntity> knownEvents = events.findAll().stream()
            .collect(Collectors.toMap(event -> event.eventCode, event -> event));
        for (Object[] item : demo) {
            String code = (String) item[0];
            EventEntity event = knownEvents.get(code);
            if (event == null) {
                event = new EventEntity();
                event.eventCode = code;
                event.name = (String) item[1];
                event.venue = (String) item[2];
                event.category = (String) item[3];
                event.startsAt = now.plusDays((Integer) item[4])
                    .withHour((Integer) item[5]).withMinute(0).withSecond(0).withNano(0);
                event.ticketPrice = new BigDecimal((String) item[6]);
                event.seatsAvailable = (Integer) item[7];
                events.save(event);
                added++;
            } else if (!event.name.equals(item[1]) || !event.venue.equals(item[2])
                || event.ticketPrice.compareTo(new BigDecimal((String) item[6])) != 0) {
                event.name = (String) item[1];
                event.venue = (String) item[2];
                event.ticketPrice = new BigDecimal((String) item[6]);
                updated++;
            }
        }
        return "Added " + added + " demo events; updated " + updated + " demo event details.";
    }

    @Transactional(readOnly = true)
    public Map<String, Object> eventForTicket(int eventId) {
        return map("event", eventView(events.findById(eventId).orElseThrow(
            () -> new ApiException("not_found", "Event not found.", HttpStatus.NOT_FOUND)
        )));
    }

    @Transactional(readOnly = true)
    public Map<String, Object> bookingView(BookingEntity booking) {
        EventEntity event = events.findById(booking.eventId).orElseThrow();
        List<String> codes = new ArrayList<>();
        for (int number = 1; number <= booking.tickets; number++) {
            codes.add(ticketCodes.create(booking.id, number));
        }
        return map(
            "id", booking.id,
            "event", eventView(event),
            "tickets", booking.tickets,
            "ticket_codes", codes,
            "total_price", booking.totalPrice,
            "booked_at", utcString(booking.bookedAt),
            "status", booking.status
        );
    }

    @Transactional(readOnly = true)
    public Map<String, Object> eventView(EventEntity event) {
        return map(
            "id", event.id,
            "event_code", event.eventCode,
            "name", event.name,
            "venue", event.venue,
            "category", event.category,
            "starts_at", utcString(event.startsAt),
            "ticket_price", event.ticketPrice,
            "seats_available", event.seatsAvailable
        );
    }

    private Map<String, Object> userView(UserEntity user) {
        UserProfileEntity profile = profiles.findById(user.id).orElse(null);
        return map(
            "id", user.id,
            "name", user.name,
            "email", user.email,
            "role", user.role,
            "phone_number", profile == null || profile.phoneNumber == null ? "" : profile.phoneNumber,
            "date_of_birth", profile == null || profile.dateOfBirth == null ? "" : profile.dateOfBirth.toString()
        );
    }

    private Map<String, Object> messageView(ContactMessageEntity message) {
        return map(
            "id", message.id,
            "name", message.name,
            "email", message.email,
            "message", message.message,
            "submitted_at", utcString(message.submittedAt)
        );
    }

    private UserEntity requireUser(int userId) {
        return users.findById(userId).orElseThrow(
            () -> new ApiException("unauthorized", "Account no longer exists.", HttpStatus.UNAUTHORIZED)
        );
    }

    private void applyEventData(EventEntity event, Map<String, Object> data, boolean update) {
        if (data == null) {
            invalid("A JSON object is required.");
        }
        if (!EVENT_FIELDS.containsAll(data.keySet())) {
            invalid("Unsupported event fields were provided.");
        }
        Map<String, Object> values = new LinkedHashMap<>();
        if (update) {
            values.put("event_code", event.eventCode);
            values.put("name", event.name);
            values.put("venue", event.venue);
            values.put("category", event.category);
            values.put("starts_at", event.startsAt.toString());
            values.put("ticket_price", event.ticketPrice);
            values.put("seats_available", event.seatsAvailable);
        }
        values.putAll(data);
        if (!values.keySet().containsAll(EVENT_FIELDS)) {
            List<String> missing = EVENT_FIELDS.stream().filter(field -> !values.containsKey(field)).sorted().toList();
            invalid("Missing required fields: " + String.join(", ", missing) + ".");
        }
        event.eventCode = requiredString(values, "event_code");
        event.name = requiredString(values, "name");
        event.venue = requiredString(values, "venue");
        if (event.eventCode.length() > 40) {
            invalid("event_code must be 40 characters or fewer.");
        }
        if (event.name.length() > 160 || event.venue.length() > 160) {
            invalid("name and venue must be 160 characters or fewer.");
        }
        String category = string(values.get("category"));
        if (category == null || !CATEGORIES.contains(category.toLowerCase(Locale.ROOT))) {
            invalid("category must be one of: concert, conference, sports, theatre.");
        }
        event.category = category.toLowerCase(Locale.ROOT);
        event.startsAt = parseDateTime(string(values.get("starts_at")), "starts_at");
        BigDecimal price;
        try {
            Object rawPrice = values.get("ticket_price");
            price = rawPrice instanceof BigDecimal decimal ? decimal : new BigDecimal(String.valueOf(rawPrice));
        } catch (NumberFormatException exception) {
            invalid("ticket_price must be a valid positive amount.");
            return;
        }
        if (price.signum() <= 0 || price.scale() > 2 || price.precision() > 10) {
            invalid("ticket_price must be positive with at most 2 decimals.");
        }
        event.ticketPrice = price;
        event.seatsAvailable = nonNegativeInteger(values.get("seats_available"));
    }

    private static int nonNegativeInteger(Object value) {
        Integer number = wholeInteger(value);
        if (number == null || number < 0) {
            invalid("seats_available must be a whole number of 0 or more.");
        }
        return number;
    }

    private static int positiveInteger(Object value, String field) {
        Integer number = wholeInteger(value);
        if (number == null || number < 1) {
            invalid(field + " must be a whole number of at least 1.");
        }
        return number;
    }

    private static Integer wholeInteger(Object value) {
        if (!(value instanceof Number number) || number instanceof Float || number instanceof Double) {
            return null;
        }
        try {
            return new BigDecimal(number.toString()).intValueExact();
        } catch (NumberFormatException | ArithmeticException exception) {
            return null;
        }
    }

    private static LocalDateTime parseDateTime(String value, String field) {
        if (value == null) {
            invalid(field + " must be a valid ISO 8601 date-time.");
        }
        try {
            return OffsetDateTime.parse(value).withOffsetSameInstant(ZoneOffset.UTC).toLocalDateTime();
        } catch (DateTimeParseException ignored) {
            try {
                return LocalDateTime.parse(value);
            } catch (DateTimeParseException exception) {
                invalid(field + " must be a valid ISO 8601 date-time.");
                return null;
            }
        }
    }

    private static LocalDateTime parseFilterDate(String value, String field) {
        if (value == null || value.isBlank()) {
            return null;
        }
        if (value.matches("\\d{4}-\\d{2}-\\d{2}")) {
            try {
                return LocalDate.parse(value).atStartOfDay();
            } catch (DateTimeParseException exception) {
                invalid(field + " must be a valid ISO 8601 date-time.");
            }
        }
        return parseDateTime(value, field);
    }

    private static BigDecimal parsePriceFilter(String value, String field) {
        if (value == null) {
            return null;
        }
        try {
            BigDecimal amount = new BigDecimal(value);
            if (amount.signum() < 0) {
                invalid(field + " must be a non-negative amount.");
            }
            return amount;
        } catch (NumberFormatException exception) {
            invalid("min_price and max_price must be valid amounts.");
            return null;
        }
    }

    private static String requiredString(Map<String, Object> data, String field) {
        String value = string(data.get(field));
        if (value == null || value.trim().isEmpty()) {
            invalid(field + " must be a non-empty string.");
        }
        return value.trim();
    }

    private static String string(Object value) {
        return value instanceof String text ? text : null;
    }

    private static String utcString(LocalDateTime value) {
        return value == null ? null : value.atOffset(ZoneOffset.UTC).toString().replace("+00:00", "Z");
    }

    private static BigDecimal sum(List<BookingEntity> bookings) {
        return bookings.stream().map(booking -> booking.totalPrice)
            .filter(Objects::nonNull).reduce(BigDecimal.ZERO, BigDecimal::add);
    }

    private static Map<String, Object> map(Object... values) {
        Map<String, Object> result = new LinkedHashMap<>();
        for (int i = 0; i < values.length; i += 2) {
            result.put((String) values[i], values[i + 1]);
        }
        return result;
    }

    private static void invalid(String message) {
        throw new ApiException("validation_error", message, HttpStatus.BAD_REQUEST);
    }

    private static void unauthorized(String message) {
        throw new ApiException("unauthorized", message, HttpStatus.UNAUTHORIZED);
    }

    private static void conflict(String message) {
        throw new ApiException("conflict", message, HttpStatus.CONFLICT);
    }

    private static void notFound(String message) {
        throw new ApiException("not_found", message, HttpStatus.NOT_FOUND);
    }
}
