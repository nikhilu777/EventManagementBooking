package com.eventmanagement.booking;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.LocalDate;

@Entity
@Table(name = "user_profiles")
public class UserProfileEntity {
    @Id
    @Column(name = "user_id")
    public Integer userId;

    @Column(name = "phone_number", length = 32)
    public String phoneNumber;

    @Column(name = "date_of_birth")
    public LocalDate dateOfBirth;

    protected UserProfileEntity() {}

    public UserProfileEntity(Integer userId) {
        this.userId = userId;
    }
}
