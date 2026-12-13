package com.eventmanagement.booking;

import com.google.zxing.BarcodeFormat;
import com.google.zxing.EncodeHintType;
import com.google.zxing.qrcode.QRCodeWriter;
import com.google.zxing.qrcode.decoder.ErrorCorrectionLevel;
import jakarta.servlet.http.HttpServletRequest;
import java.nio.charset.StandardCharsets;
import java.util.EnumMap;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import com.google.zxing.common.BitMatrix;

@RestController
@RequestMapping("/api")
public class ApiController {
    private final BookingService service;
    private final JwtService jwtService;
    private final TicketCodeService ticketCodes;
    private final String adminAccessCode;

    public ApiController(
        BookingService service,
        JwtService jwtService,
        TicketCodeService ticketCodes,
        @Value("${app.admin.access-code:}") String adminAccessCode
    ) {
        this.service = service;
        this.jwtService = jwtService;
        this.ticketCodes = ticketCodes;
        this.adminAccessCode = adminAccessCode;
    }

    @PostMapping("/auth/register")
    public ResponseEntity<Map<String, Object>> register(@RequestBody(required = false) Map<String, Object> body) {
        return ResponseEntity.status(HttpStatus.CREATED).body(service.register(requireBody(body)));
    }

    @PostMapping("/auth/login")
    public Map<String, Object> login(@RequestBody(required = false) Map<String, Object> body) {
        Map<String, Object> data = requireBody(body);
        String email = string(data.get("email"));
        String password = string(data.get("password"));
        if (email == null || password == null) {
            throw new ApiException("validation_error", "email and password are required.", HttpStatus.BAD_REQUEST);
        }
        UserEntity user = service.authenticate(email, password);
        if ("admin".equals(user.role)) {
            throw new ApiException(
                "admin_login_required",
                "Administrator accounts must use the admin sign-in tab.",
                HttpStatus.FORBIDDEN
            );
        }
        return loginResponse(user, false);
    }

    @PostMapping("/auth/admin-login")
    public Map<String, Object> adminLogin(@RequestBody(required = false) Map<String, Object> body) {
        Map<String, Object> data = requireBody(body);
        String email = string(data.get("email"));
        String password = string(data.get("password"));
        String code = string(data.get("code"));
        if (email == null || email.isEmpty() || password == null || password.isEmpty()
            || code == null || code.isEmpty()) {
            throw new ApiException(
                "validation_error",
                "email, password, and code are required.",
                HttpStatus.BAD_REQUEST
            );
        }
        if (adminAccessCode.isBlank()) {
            throw new ApiException(
                "configuration_error",
                "Administrator sign-in is not configured.",
                HttpStatus.SERVICE_UNAVAILABLE
            );
        }
        return loginResponse(service.authenticateAdmin(email, password, code), true);
    }

    @GetMapping("/events")
    public Map<String, Object> listEvents(@RequestParam Map<String, String> filters) {
        return service.listEvents(filters);
    }

    @GetMapping("/events/search")
    public Map<String, Object> searchEvents(@RequestParam Map<String, String> filters) {
        return service.listEvents(filters);
    }

    @PostMapping("/events")
    public ResponseEntity<Map<String, Object>> createEvent(
        @RequestBody(required = false) Map<String, Object> body,
        HttpServletRequest request
    ) {
        requireAdmin(request);
        return ResponseEntity.status(HttpStatus.CREATED).body(service.createEvent(body));
    }

    @PutMapping("/events/{eventId}")
    public Map<String, Object> updateEvent(
        @PathVariable int eventId,
        @RequestBody(required = false) Map<String, Object> body,
        HttpServletRequest request
    ) {
        requireAdmin(request);
        return service.updateEvent(eventId, body);
    }

    @DeleteMapping("/events/{eventId}")
    public Map<String, Object> deleteEvent(@PathVariable int eventId, HttpServletRequest request) {
        requireAdmin(request);
        return service.deleteEvent(eventId);
    }

    @PostMapping("/events/{eventId}/add-seats")
    public Map<String, Object> addSeats(
        @PathVariable int eventId,
        @RequestBody(required = false) Map<String, Object> body,
        HttpServletRequest request
    ) {
        requireAdmin(request);
        return service.addSeats(eventId, body == null ? null : body.get("seats"));
    }

    @PostMapping("/events/{eventId}/book")
    public ResponseEntity<Map<String, Object>> bookEvent(
        @PathVariable int eventId,
        @RequestBody(required = false) Map<String, Object> body,
        HttpServletRequest request
    ) {
        int userId = requireUser(request);
        return ResponseEntity.status(HttpStatus.CREATED)
            .body(service.bookEvent(userId, eventId, body == null ? null : body.get("tickets")));
    }

    @GetMapping("/bookings/me")
    public Map<String, Object> myBookings(HttpServletRequest request) {
        return service.myBookings(requireUser(request));
    }

    @PostMapping("/bookings/{bookingId}/cancel")
    public Map<String, Object> cancelBooking(@PathVariable int bookingId, HttpServletRequest request) {
        return service.cancelBooking(requireUser(request), bookingId);
    }

    @GetMapping("/users/me")
    public Map<String, Object> getProfile(HttpServletRequest request) {
        return service.userProfile(requireUser(request));
    }

    @PatchMapping("/users/me")
    public Map<String, Object> updateProfile(
        @RequestBody(required = false) Map<String, Object> body,
        HttpServletRequest request
    ) {
        return service.updateProfile(requireUser(request), body);
    }

    @PostMapping("/contact/careers")
    public ResponseEntity<Map<String, Object>> contact(
        @RequestBody(required = false) Map<String, Object> body
    ) {
        return ResponseEntity.status(HttpStatus.CREATED).body(service.submitContactMessage(requireBody(body)));
    }

    @GetMapping("/admin/dashboard")
    public Map<String, Object> dashboard(HttpServletRequest request) {
        requireAdmin(request);
        return service.dashboard();
    }

    @GetMapping("/admin/events")
    public Map<String, Object> adminEvents(HttpServletRequest request) {
        requireAdmin(request);
        return service.listAllEvents();
    }

    @GetMapping("/admin/bookings")
    public Map<String, Object> adminBookings(HttpServletRequest request) {
        requireAdmin(request);
        return service.listAllBookings();
    }

    @GetMapping("/admin/messages")
    public Map<String, Object> adminMessages(HttpServletRequest request) {
        requireAdmin(request);
        return service.listMessages();
    }

    @DeleteMapping("/admin/messages/{messageId}")
    public Map<String, Object> deleteMessage(@PathVariable int messageId, HttpServletRequest request) {
        requireAdmin(request);
        return service.deleteMessage(messageId);
    }

    @PostMapping("/admin/tickets/verify")
    public Map<String, Object> verifyTicket(
        @RequestBody(required = false) Map<String, Object> body,
        HttpServletRequest request
    ) {
        requireAdmin(request);
        String ticketCode = body == null ? null : string(body.get("ticket_code"));
        if (ticketCode == null || ticketCode.isEmpty()) {
            throw new ApiException("validation_error", "ticket_code is required.", HttpStatus.BAD_REQUEST);
        }
        return service.verifyTicket(ticketCode);
    }

    @GetMapping(value = "/tickets/{ticketCode}/qr.svg", produces = "image/svg+xml")
    public ResponseEntity<byte[]> ticketQr(@PathVariable String ticketCode) {
        return qrResponse(ticketCode, false);
    }

    @GetMapping(value = "/tickets/{ticketCode}/download.svg", produces = "image/svg+xml")
    public ResponseEntity<byte[]> downloadTicketQr(@PathVariable String ticketCode) {
        return qrResponse(ticketCode, true);
    }

    private ResponseEntity<byte[]> qrResponse(String code, boolean attachment) {
        TicketCodeService.TicketPayload payload = ticketCodes.read(code);
        if (payload == null) {
            throw new ApiException("not_found", "Ticket code is invalid.", HttpStatus.NOT_FOUND);
        }
        BookingEntity booking = service.bookingForTicket(payload);
        int size = 33;
        try {
            Map<EncodeHintType, Object> hints = new EnumMap<>(EncodeHintType.class);
            hints.put(EncodeHintType.ERROR_CORRECTION, ErrorCorrectionLevel.M);
            BitMatrix matrix = new QRCodeWriter().encode(code, BarcodeFormat.QR_CODE, size, size, hints);
            int border = 4;
            StringBuilder svg = new StringBuilder(
                "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 "
                    + (matrix.getWidth() + border * 2) + " " + (matrix.getHeight() + border * 2)
                    + "\" shape-rendering=\"crispEdges\"><rect width=\"100%\" height=\"100%\" fill=\"#fff\"/>"
            );
            for (int y = 0; y < matrix.getHeight(); y++) {
                for (int x = 0; x < matrix.getWidth(); x++) {
                    if (matrix.get(x, y)) {
                        svg.append("<rect x=\"").append(x + border).append("\" y=\"")
                            .append(y + border).append("\" width=\"1\" height=\"1\" fill=\"#000\"/>");
                    }
                }
            }
            svg.append("</svg>");
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.parseMediaType("image/svg+xml"));
            headers.setCacheControl(CacheControl.noStore().cachePrivate());
            if (attachment) {
                headers.set(HttpHeaders.CONTENT_DISPOSITION,
                    "attachment; filename=\"event-ticket-" + booking.id + "-"
                        + payload.ticketNumber() + ".svg\"");
            }
            return new ResponseEntity<>(svg.toString().getBytes(StandardCharsets.UTF_8), headers, HttpStatus.OK);
        } catch (Exception exception) {
            throw new IllegalStateException("Unable to generate ticket QR code.", exception);
        }
    }

    private Map<String, Object> loginResponse(UserEntity user, boolean adminCodeVerified) {
        return Map.of(
            "access_token", jwtService.createToken(user, adminCodeVerified),
            "user", service.userProfile(user.id).get("user")
        );
    }

    private int requireUser(HttpServletRequest request) {
        Object value = request.getAttribute("userId");
        if (!(value instanceof Integer userId)) {
            throw new ApiException("unauthorized", "Authentication is required.", HttpStatus.UNAUTHORIZED);
        }
        service.authorizeUser(userId);
        return userId;
    }

    private void requireAdmin(HttpServletRequest request) {
        int userId = requireUser(request);
        service.authorizeAdmin(
            userId,
            Boolean.TRUE.equals(request.getAttribute("adminCodeVerified"))
        );
    }

    private static Map<String, Object> requireBody(Map<String, Object> body) {
        if (body == null) {
            throw new ApiException("validation_error", "A JSON object is required.", HttpStatus.BAD_REQUEST);
        }
        return body;
    }

    private static String string(Object value) {
        return value instanceof String text ? text : null;
    }
}
