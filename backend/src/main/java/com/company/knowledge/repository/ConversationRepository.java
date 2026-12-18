package com.company.knowledge.repository;

import com.company.knowledge.entity.Conversation;
import com.company.knowledge.entity.User;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface ConversationRepository extends JpaRepository<Conversation, Long> {

    Page<Conversation> findByUserOrderByUpdatedAtDesc(User user, Pageable pageable);
}
