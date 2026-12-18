package com.company.knowledge.controller;

import com.company.knowledge.dto.AnswerResponse;
import com.company.knowledge.dto.ConversationResponse;
import com.company.knowledge.dto.QuestionRequest;
import com.company.knowledge.entity.User;
import com.company.knowledge.service.ChatService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.web.PageableDefault;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/chat")
@RequiredArgsConstructor
public class ChatController {

    private final ChatService chatService;

    @PostMapping("/ask")
    public ResponseEntity<AnswerResponse> askQuestion(
            @Valid @RequestBody QuestionRequest request,
            @AuthenticationPrincipal User user) {
        return ResponseEntity.ok(chatService.askQuestion(request, user));
    }

    @GetMapping("/conversations")
    public ResponseEntity<Page<ConversationResponse>> getConversations(
            @AuthenticationPrincipal User user,
            @PageableDefault(size = 20) Pageable pageable) {
        return ResponseEntity.ok(chatService.getUserConversations(user, pageable));
    }

    @GetMapping("/conversations/{id}")
    public ResponseEntity<ConversationResponse> getConversation(
            @PathVariable Long id,
            @AuthenticationPrincipal User user) {
        return ResponseEntity.ok(chatService.getConversation(id, user));
    }

    @DeleteMapping("/conversations/{id}")
    public ResponseEntity<Map<String, String>> deleteConversation(
            @PathVariable Long id,
            @AuthenticationPrincipal User user) {
        chatService.deleteConversation(id, user);
        return ResponseEntity.ok(Map.of("message", "Conversation deleted"));
    }
}
