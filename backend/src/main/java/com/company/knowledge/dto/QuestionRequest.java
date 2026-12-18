package com.company.knowledge.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.Data;

@Data
public class QuestionRequest {

    @NotBlank(message = "Question cannot be empty")
    @Size(max = 1000, message = "Question too long")
    private String question;

    private Long conversationId;
}
