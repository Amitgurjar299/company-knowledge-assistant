package com.company.knowledge.service;

import com.company.knowledge.dto.AnswerResponse;
import lombok.RequiredArgsConstructor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestTemplate;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class AiServiceClient {

    private static final Logger log = LoggerFactory.getLogger(AiServiceClient.class);

    private final RestTemplate restTemplate;

    @Value("${app.ai-service.url}")
    private String aiServiceUrl;

    public int processDocument(Long documentId, String filePath) {
        try {
            Map<String, Object> request = new HashMap<>();
            request.put("document_id", documentId);
            request.put("file_path", filePath);

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);

            HttpEntity<Map<String, Object>> entity = new HttpEntity<>(request, headers);

            ResponseEntity<Map<String, Object>> response = restTemplate.exchange(
                    aiServiceUrl + "/process-document",
                    HttpMethod.POST,
                    entity,
                    new ParameterizedTypeReference<Map<String, Object>>() {});

            if (response.getStatusCode().is2xxSuccessful() && response.getBody() != null) {
                Object chunks = response.getBody().get("chunks_created");
                return chunks != null ? Integer.parseInt(chunks.toString()) : 0;
            }
            return 0;

        } catch (RestClientException e) {
            log.error("Failed to process document in AI service: {}", e.getMessage(), e);
            throw new RuntimeException("AI service unavailable: " + e.getMessage());
        }
    }

    public AnswerResponse askQuestion(String question, String userRole, Long userId) {
        try {
            Map<String, Object> request = new HashMap<>();
            request.put("question", question);
            request.put("user_role", userRole);
            request.put("user_id", userId);

            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);

            HttpEntity<Map<String, Object>> entity = new HttpEntity<>(request, headers);

            ResponseEntity<Map<String, Object>> response = restTemplate.exchange(
                    aiServiceUrl + "/ask",
                    HttpMethod.POST,
                    entity,
                    new ParameterizedTypeReference<Map<String, Object>>() {});

            if (response.getStatusCode().is2xxSuccessful() && response.getBody() != null) {
                Map<String, Object> body = response.getBody();
                return mapToAnswerResponse(body);
            }

            return AnswerResponse.builder()
                    .answer("Unable to get an answer at this time.")
                    .sources(List.of())
                    .build();

        } catch (RestClientException e) {
            log.error("Failed to get answer from AI service: {}", e.getMessage(), e);
            throw new RuntimeException("AI service error: " + e.getMessage());
        }
    }

    public void deleteDocument(Long documentId) {
        try {
            restTemplate.delete(aiServiceUrl + "/documents/" + documentId);
        } catch (RestClientException e) {
            log.warn("Could not delete document {} from AI service: {}",
                    documentId, e.getMessage());
        }
    }

    @SuppressWarnings("unchecked")
    private AnswerResponse mapToAnswerResponse(Map<String, Object> body) {
        String answer = (String) body.getOrDefault("answer", "No answer available.");

        List<AnswerResponse.SourceReference> sources = List.of();
        Object rawSources = body.get("sources");
        if (rawSources instanceof List<?> sourceList) {
            sources = sourceList.stream()
                    .filter(s -> s instanceof Map)
                    .map(s -> {
                        Map<?, ?> src = (Map<?, ?>) s;
                        return AnswerResponse.SourceReference.builder()
                                .documentTitle((String) src.get("document_title"))
                                .filename((String) src.get("filename"))
                                .pageNumber(src.get("page_number") != null ?
                                        Integer.parseInt(src.get("page_number").toString()) : null)
                                .category((String) src.get("category"))
                                .relevanceScore(src.get("relevance_score") != null ?
                                        Double.parseDouble(src.get("relevance_score").toString()) : null)
                                .build();
                    })
                    .collect(java.util.stream.Collectors.toList());
        }

        return AnswerResponse.builder()
                .answer(answer)
                .sources(sources)
                .build();
    }
}
