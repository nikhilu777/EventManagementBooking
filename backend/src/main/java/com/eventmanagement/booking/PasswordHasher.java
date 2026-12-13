package com.eventmanagement.booking;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import org.bouncycastle.crypto.generators.SCrypt;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.stereotype.Component;

@Component
public class PasswordHasher {
    private final BCryptPasswordEncoder bcrypt = new BCryptPasswordEncoder();

    public String encode(String password) {
        return bcrypt.encode(password);
    }

    public boolean matchesAndUpgrade(String password, UserEntity user, UserRepository users) {
        String encoded = user.passwordHash;
        if (encoded.startsWith("$2a$") || encoded.startsWith("$2b$") || encoded.startsWith("$2y$")) {
            return bcrypt.matches(password, encoded);
        }
        try {
            boolean matches = encoded.startsWith("scrypt:")
                ? matchesScrypt(password, encoded)
                : encoded.startsWith("pbkdf2:")
                    && matchesPbkdf2(password, encoded);
            if (matches) {
                user.passwordHash = encode(password);
                users.save(user);
            }
            return matches;
        } catch (Exception exception) {
            return false;
        }
    }

    private static boolean matchesScrypt(String password, String encoded) {
        String[] parts = encoded.split("\\$", -1);
        if (parts.length != 3) {
            return false;
        }
        String[] parameters = parts[0].split(":");
        if (parameters.length != 4 || !parameters[0].equals("scrypt")) {
            return false;
        }
        int cost = Integer.parseInt(parameters[1]);
        int blockSize = Integer.parseInt(parameters[2]);
        int parallelization = Integer.parseInt(parameters[3]);
        byte[] expected = HexFormat.of().parseHex(parts[2]);
        byte[] actual = SCrypt.generate(
            password.getBytes(StandardCharsets.UTF_8),
            parts[1].getBytes(StandardCharsets.UTF_8),
            cost,
            blockSize,
            parallelization,
            expected.length
        );
        return MessageDigest.isEqual(actual, expected);
    }

    private static boolean matchesPbkdf2(String password, String encoded) throws Exception {
        String[] parts = encoded.split("\\$", -1);
        if (parts.length != 3) {
            return false;
        }
        String[] parameters = parts[0].split(":");
        if (parameters.length < 2 || !parameters[0].equals("pbkdf2")) {
            return false;
        }
        String algorithm = parameters[1].toUpperCase(java.util.Locale.ROOT);
        if (!algorithm.matches("SHA(1|224|256|384|512)")) {
            return false;
        }
        int iterations = parameters.length > 2 ? Integer.parseInt(parameters[2]) : 600_000;
        String macName = "Hmac" + algorithm;
        byte[] salt = parts[1].getBytes(StandardCharsets.UTF_8);
        byte[] passwordBytes = password.getBytes(StandardCharsets.UTF_8);
        byte[] expected = HexFormat.of().parseHex(parts[2]);
        Mac mac = Mac.getInstance(macName);
        mac.init(new SecretKeySpec(passwordBytes, macName));
        int hLen = mac.getMacLength();
        int blocks = (expected.length + hLen - 1) / hLen;
        byte[] actual = new byte[expected.length];
        for (int block = 1; block <= blocks; block++) {
            mac.update(salt);
            byte[] u = mac.doFinal(new byte[] {
                (byte) (block >>> 24), (byte) (block >>> 16), (byte) (block >>> 8), (byte) block
            });
            byte[] accumulator = u.clone();
            for (int round = 1; round < iterations; round++) {
                u = mac.doFinal(u);
                for (int i = 0; i < accumulator.length; i++) {
                    accumulator[i] ^= u[i];
                }
            }
            int offset = (block - 1) * hLen;
            System.arraycopy(accumulator, 0, actual, offset, Math.min(hLen, actual.length - offset));
        }
        return MessageDigest.isEqual(actual, expected);
    }
}
