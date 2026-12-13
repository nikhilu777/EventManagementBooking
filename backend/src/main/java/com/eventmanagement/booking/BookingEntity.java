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
@Table(name = "bookings", indexes = @Index(name = "ix_bookings_status", columnList = "status"))
public class BookingEntity {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Integer id;

    @Column(name = "user_id", nullable = false)
    public Integer userId;

    @Column(name = "event_id", nullable = false)
    public Integer eventId;

    @Column(nullable = false)
    public Integer tickets;

    @Column(name = "total_price", nullable = false, precision = 10, scale = 2)
    public BigDecimal totalPrice;

    @CreationTimestamp
    @Column(name = "booked_at", nullable = false, updatable = false)
    public LocalDateTime bookedAt;

    @Column(nullable = false, length = 20)
    public String status = "confirmed";

    protected BookingEntity() {}
}
