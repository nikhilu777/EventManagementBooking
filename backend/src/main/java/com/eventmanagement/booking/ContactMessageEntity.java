package com.eventmanagement.booking;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Lob;
import jakarta.persistence.Table;
import java.time.LocalDateTime;
import org.hibernate.annotations.CreationTimestamp;

@Entity
@Table(name = "contact_messages")
public class ContactMessageEntity {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Integer id;

    @Column(nullable = false, length = 120)
    public String name;

    @Column(nullable = false, length = 254)
    public String email;

    @Lob
    @Column(nullable = false)
    public String message;

    @CreationTimestamp
    @Column(name = "submitted_at", nullable = false, updatable = false)
    public LocalDateTime submittedAt;

    protected ContactMessageEntity() {}

    public ContactMessageEntity(String name, String email, String message) {
        this.name = name;
        this.email = email;
        this.message = message;
    }
}
