package com.company.knowledge.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class DocumentResponse {

    private Long id;
    private String title;
    private String originalFilename;
    private String fileType;
    private Long fileSize;
    private String categoryName;
    private String uploadedBy;
    private String status;
    private Integer totalChunks;
    private String description;
    private LocalDateTime createdAt;
}
