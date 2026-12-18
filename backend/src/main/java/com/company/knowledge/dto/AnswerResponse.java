package com.company.knowledge.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class AnswerResponse {

    private String answer;
    private List<SourceReference> sources;
    private Long conversationId;
    private Long messageId;
    private boolean cached;

    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class SourceReference {
        private String documentTitle;
        private String filename;
        private Integer pageNumber;
        private String category;
        private Double relevanceScore;
    }
}
