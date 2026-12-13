package com.eventmanagement.booking;

import java.io.Console;
import java.util.Locale;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Component;

@Component
public class AdministrationRunner implements ApplicationRunner {
    private final UserRepository users;
    private final BookingService service;
    private final PasswordHasher passwordHasher;

    public AdministrationRunner(UserRepository users, BookingService service, PasswordHasher passwordHasher) {
        this.users = users;
        this.service = service;
        this.passwordHasher = passwordHasher;
    }

    @Override
    public void run(ApplicationArguments arguments) {
        if (arguments.containsOption("create-admin")) {
            createAdmin();
        }
        if (arguments.containsOption("seed-demo-events")) {
            System.out.println(service.seedDemoEvents());
        }
    }

    private void createAdmin() {
        Console console = System.console();
        if (console == null) {
            throw new IllegalStateException("Run --create-admin from a terminal to enter the password securely.");
        }
        String name = console.readLine("Administrator name: ").trim();
        String email = console.readLine("Administrator email: ").trim().toLowerCase(Locale.ROOT);
        char[] password = console.readPassword("Password: ");
        char[] confirmation = console.readPassword("Confirm password: ");
        if (name.isBlank() || email.isBlank()) {
            throw new IllegalArgumentException("Administrator name and email are required.");
        }
        if (password.length < 8) {
            throw new IllegalArgumentException("Password must contain at least 8 characters.");
        }
        if (!java.util.Arrays.equals(password, confirmation)) {
            throw new IllegalArgumentException("Passwords do not match.");
        }
        if (users.existsByEmail(email)) {
            throw new IllegalArgumentException("An account with that email already exists.");
        }
        UserEntity admin = new UserEntity();
        admin.name = name;
        admin.email = email;
        admin.passwordHash = passwordHasher.encode(new String(password));
        admin.role = "admin";
        users.save(admin);
        java.util.Arrays.fill(password, '\0');
        java.util.Arrays.fill(confirmation, '\0');
        System.out.println("Administrator account created for " + email + ".");
    }
}
