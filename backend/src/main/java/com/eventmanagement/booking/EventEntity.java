package com.eventmanagement.booking;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Index;
import jakarta.persistence.Table;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import org.hibernate.annotations.CreationTimestamp;

@Entity
@Table(name = "events", indexes = {
    @Index(name = "ix_events_event_code", columnList = "event_code", unique = true),
    @Index(name = "ix_events_category", columnList = "category"),
    @Index(name = "ix_events_starts_at", columnList = "starts_at")
})
public class EventEntity {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Integer id;

    @Column(name = "event_code", nullable = false, unique = true, length = 40)
    public String eventCode;

    @Column(nullable = false, length = 160)
    public String name;

    @Column(nullable = false, length = 160)
    public String venue;

    @Column(nullable = false, length = 40)
    public String category;

    @Column(name = "starts_at", nullable = false)
    public LocalDateTime startsAt;

    @Column(name = "ticket_price", nullable = false, precision = 10, scale = 2)
    public BigDecimal ticketPrice;

    @Column(name = "seats_available", nullable = false)
    public Integer seatsAvailable;

    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false)
    public LocalDateTime createdAt;

    protected EventEntity() {}
}
