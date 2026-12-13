package com.eventmanagement.booking;

import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ContactMessageRepository extends JpaRepository<ContactMessageEntity, Integer> {
    List<ContactMessageEntity> findAllByOrderBySubmittedAtDescIdDesc();
}
