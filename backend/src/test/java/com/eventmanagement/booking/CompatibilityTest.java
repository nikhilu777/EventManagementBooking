package com.eventmanagement.booking;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;

import com.fasterxml.jackson.databind.ObjectMapper;
import io.jsonwebtoken.Claims;
import org.junit.jupiter.api.Test;

class CompatibilityTest {
    @Test
    void acceptsAndUpgradesWerkzeugScryptPasswords() {
        PasswordHasher hasher = new PasswordHasher();
        UserEntity user = new UserEntity();
        user.passwordHash = "scrypt:32768:8:1$vcPvQcyg3W2M2xKo$a9818df54a852f483fb97875d158430eabf09d0873bf4e9bdb58d5c84d7e237ebe5853f638b715d5da453064319aad7449a61f8bd56149566ca625ef5135f9fe";
        UserRepository users = mock(UserRepository.class);

        assertTrue(hasher.matchesAndUpgrade("migration-test-password", user, users));
        assertTrue(user.passwordHash.startsWith("$2"));
        verify(users).save(user);
        assertFalse(hasher.matchesAndUpgrade("incorrect-password", user, users));
    }

    @Test
    void preservesExistingSignedTicketCodes() {
        String secret = "test-secret-value-that-is-at-least-thirty-two-characters";
        TicketCodeService ticketCodes = new TicketCodeService(secret, new ObjectMapper());
        String pythonTicketCode = "eyJib29raW5nX2lkIjoxMjMsInRpY2tldF9udW1iZXIiOjJ9.Zool9NgI0YiO17CNIhZQ8NYEcc4";

        TicketCodeService.TicketPayload payload = ticketCodes.read(pythonTicketCode);

        assertNotNull(payload);
        assertEquals(123, payload.bookingId());
        assertEquals(2, payload.ticketNumber());
        assertEquals(pythonTicketCode, ticketCodes.create(123, 2));
        assertNull(ticketCodes.read(pythonTicketCode + "x"));
    }

    @Test
    void createsJwtWithIdentityAndRoleClaims() {
        JwtService jwtService = new JwtService("jwt-secret-value-that-is-at-least-thirty-two-characters");
        UserEntity user = new UserEntity();
        user.id = 42;
        user.role = "admin";

        Claims claims = jwtService.parse(jwtService.createToken(user, true));

        assertEquals("42", claims.getSubject());
        assertEquals("admin", claims.get("role"));
        assertEquals(true, claims.get("admin_code_verified"));
    }
}
