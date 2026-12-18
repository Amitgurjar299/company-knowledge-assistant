package com.company.knowledge.service;

import com.company.knowledge.dto.AnswerResponse;
import com.company.knowledge.dto.ConversationResponse;
import com.company.knowledge.dto.QuestionRequest;
import com.company.knowledge.entity.Conversation;
import com.company.knowledge.entity.Message;
import com.company.knowledge.entity.User;
import com.company.knowledge.repository.ConversationRepository;
import com.company.knowledge.repository.MessageRepository;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Duration;
import java.util.HexFormat;
import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class ChatService {

    private static final Logger log = LoggerFactory.getLogger(ChatService.class);
    private static final String CACHE_PREFIX = "chat:answer:";
    private static final Duration CACHE_TTL = Duration.ofHours(1);

    private final ConversationRepository conversationRepository;
    private final MessageRepository messageRepository;
    private final AiServiceClient aiServiceClient;
    private final RedisTemplate<String, Object> redisTemplate;
    private final ObjectMapper objectMapper;

    @Transactional
    public AnswerResponse askQuestion(QuestionRequest request, User user) {
        // Check cache first
        String cacheKey = buildCacheKey(request.getQuestion(), user.getRole().name());
        AnswerResponse cachedResponse = getCachedAnswer(cacheKey);

        if (cachedResponse != null) {
            log.info("Cache hit for question: {}", request.getQuestion());
            cachedResponse.setCached(true);
            return saveToConversation(cachedResponse, request, user, true);
        }

        // Get answer from AI service
        AnswerResponse aiResponse = aiServiceClient.askQuestion(
                request.getQuestion(),
                user.getRole().name(),
                user.getId());

        // Cache the response
        cacheAnswer(cacheKey, aiResponse);

        return saveToConversation(aiResponse, request, user, false);
    }

    @Transactional
    private AnswerResponse saveToConversation(AnswerResponse response,
                                               QuestionRequest request,
                                               User user,
                                               boolean cached) {
        Conversation conversation;

        if (request.getConversationId() != null) {
            conversation = conversationRepository.findById(request.getConversationId())
                    .filter(c -> c.getUser().getId().equals(user.getId()))
                    .orElseGet(() -> createNewConversation(user, request.getQuestion()));
        } else {
            conversation = createNewConversation(user, request.getQuestion());
        }

        // Save user message
        Message userMessage = Message.builder()
                .conversation(conversation)
                .role(Message.MessageRole.USER)
                .content(request.getQuestion())
                .build();
        messageRepository.save(userMessage);

        // Save assistant message
        String sourcesJson = null;
        try {
            if (response.getSources() != null && !response.getSources().isEmpty()) {
                sourcesJson = objectMapper.writeValueAsString(response.getSources());
            }
        } catch (JsonProcessingException e) {
            log.warn("Could not serialize sources: {}", e.getMessage());
        }

        Message assistantMessage = Message.builder()
                .conversation(conversation)
                .role(Message.MessageRole.ASSISTANT)
                .content(response.getAnswer())
                .sources(sourcesJson)
                .cached(cached)
                .build();
        messageRepository.save(assistantMessage);

        // Update conversation title from first question
        if (conversation.getTitle() == null) {
            String title = request.getQuestion().length() > 80
                    ? request.getQuestion().substring(0, 80) + "..."
                    : request.getQuestion();
            conversation.setTitle(title);
            conversationRepository.save(conversation);
        }

        response.setConversationId(conversation.getId());
        response.setMessageId(assistantMessage.getId());
        response.setCached(cached);

        return response;
    }

    private Conversation createNewConversation(User user, String firstQuestion) {
        Conversation conversation = Conversation.builder()
                .user(user)
                .build();
        return conversationRepository.save(conversation);
    }

    public Page<ConversationResponse> getUserConversations(User user, Pageable pageable) {
        return conversationRepository.findByUserOrderByUpdatedAtDesc(user, pageable)
                .map(this::mapToResponse);
    }

    public ConversationResponse getConversation(Long id, User user) {
        Conversation conversation = conversationRepository.findById(id)
                .orElseThrow(() -> new IllegalArgumentException(
                        "Conversation not found: " + id));

        if (!conversation.getUser().getId().equals(user.getId())) {
            throw new SecurityException("Access denied to conversation: " + id);
        }

        return mapToResponseWithMessages(conversation);
    }

    @Transactional
    public void deleteConversation(Long id, User user) {
        Conversation conversation = conversationRepository.findById(id)
                .orElseThrow(() -> new IllegalArgumentException(
                        "Conversation not found: " + id));

        if (!conversation.getUser().getId().equals(user.getId())
                && user.getRole() != User.Role.ADMIN) {
            throw new SecurityException("Access denied");
        }

        conversationRepository.delete(conversation);
    }

    // --- Cache helpers ---

    private String buildCacheKey(String question, String role) {
        try {
            String input = role + ":" + question.toLowerCase().trim();
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest(input.getBytes());
            return CACHE_PREFIX + HexFormat.of().formatHex(hash);
        } catch (NoSuchAlgorithmException e) {
            return CACHE_PREFIX + role + ":" + question.hashCode();
        }
    }

    private AnswerResponse getCachedAnswer(String key) {
        try {
            Object cached = redisTemplate.opsForValue().get(key);
            if (cached != null) {
                if (cached instanceof AnswerResponse) return (AnswerResponse) cached;
                return objectMapper.convertValue(cached, AnswerResponse.class);
            }
        } catch (Exception e) {
            log.warn("Cache read failed: {}", e.getMessage());
        }
        return null;
    }

    private void cacheAnswer(String key, AnswerResponse response) {
        try {
            redisTemplate.opsForValue().set(key, response, CACHE_TTL);
        } catch (Exception e) {
            log.warn("Cache write failed: {}", e.getMessage());
        }
    }

    private ConversationResponse mapToResponse(Conversation conversation) {
        return ConversationResponse.builder()
                .id(conversation.getId())
                .title(conversation.getTitle())
                .createdAt(conversation.getCreatedAt())
                .updatedAt(conversation.getUpdatedAt())
                .build();
    }

    private ConversationResponse mapToResponseWithMessages(Conversation conversation) {
        List<ConversationResponse.MessageResponse> messages =
                messageRepository.findByConversationOrderByCreatedAtAsc(conversation)
                        .stream()
                        .map(msg -> ConversationResponse.MessageResponse.builder()
                                .id(msg.getId())
                                .role(msg.getRole().name())
                                .content(msg.getContent())
                                .sources(msg.getSources())
                                .cached(msg.isCached())
                                .createdAt(msg.getCreatedAt())
                                .build())
                        .collect(Collectors.toList());

        return ConversationResponse.builder()
                .id(conversation.getId())
                .title(conversation.getTitle())
                .createdAt(conversation.getCreatedAt())
                .updatedAt(conversation.getUpdatedAt())
                .messages(messages)
                .build();
    }
}
