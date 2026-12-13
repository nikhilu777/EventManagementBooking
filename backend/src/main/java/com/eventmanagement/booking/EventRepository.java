package com.eventmanagement.booking;

import jakarta.persistence.LockModeType;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface EventRepository extends JpaRepository<EventEntity, Integer> {
    boolean existsByEventCode(String eventCode);
    Optional<EventEntity> findByEventCode(String eventCode);
    List<EventEntity> findAllByOrderByStartsAtAscIdAsc();

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select e from EventEntity e where e.id = :id")
    Optional<EventEntity> findLockedById(@Param("id") Integer id);
}
