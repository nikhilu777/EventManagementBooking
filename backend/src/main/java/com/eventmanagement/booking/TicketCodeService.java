package com.eventmanagement.booking;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.Map;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

@Service
public class TicketCodeService {
    private final byte[] secret;
    private final ObjectMapper objectMapper;

    public TicketCodeService(
        @Value("${app.ticket.secret}") String secret,
        ObjectMapper objectMapper
    ) {
        if (secret == null || secret.length() < 32) {
            throw new IllegalStateException("SECRET_KEY must contain at least 32 characters.");
        }
        this.secret = secret.getBytes(StandardCharsets.UTF_8);
        this.objectMapper = objectMapper;
    }

    public String create(int bookingId, int ticketNumber) {
        try {
            Map<String, Integer> values = new LinkedHashMap<>();
            values.put("booking_id", bookingId);
            values.put("ticket_number", ticketNumber);
            byte[] payload = objectMapper.writeValueAsBytes(values);
            String encodedPayload = Base64.getUrlEncoder().withoutPadding().encodeToString(payload);
            return encodedPayload + "." + Base64.getUrlEncoder().withoutPadding()
                .encodeToString(sign(encodedPayload));
        } catch (Exception exception) {
            throw new IllegalStateException("Unable to create ticket code.", exception);
        }
    }

    public TicketPayload read(String token) {
        try {
            String[] parts = token.split("\\.", -1);
            if (parts.length != 2) {
                return null;
            }
            byte[] providedSignature = Base64.getUrlDecoder().decode(parts[1]);
            if (!MessageDigest.isEqual(sign(parts[0]), providedSignature)) {
                return null;
            }
            byte[] payload = Base64.getUrlDecoder().decode(parts[0]);
            Map<?, ?> values = objectMapper.readValue(payload, Map.class);
            Object bookingId = values.get("booking_id");
            Object ticketNumber = values.get("ticket_number");
            if (!(bookingId instanceof Number) || !(ticketNumber instanceof Number)) {
                return null;
            }
            int id = ((Number) bookingId).intValue();
            int number = ((Number) ticketNumber).intValue();
            if (id < 1 || number < 1) {
                return null;
            }
            return new TicketPayload(id, number);
        } catch (Exception exception) {
            return null;
        }
    }

    private byte[] sign(String value) throws Exception {
        byte[] salt = "event-ticket-v1signer".getBytes(StandardCharsets.UTF_8);
        byte[] derivedKey = MessageDigest.getInstance("SHA-1").digest(concat(salt, secret));
        Mac mac = Mac.getInstance("HmacSHA1");
        mac.init(new SecretKeySpec(derivedKey, "HmacSHA1"));
        return mac.doFinal(value.getBytes(StandardCharsets.UTF_8));
    }

    private static byte[] concat(byte[] left, byte[] right) {
        byte[] result = new byte[left.length + right.length];
        System.arraycopy(left, 0, result, 0, left.length);
        System.arraycopy(right, 0, result, left.length, right.length);
        return result;
    }

    public record TicketPayload(int bookingId, int ticketNumber) {}
}
