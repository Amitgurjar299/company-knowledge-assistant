package com.company.knowledge.service;

import com.company.knowledge.dto.DocumentResponse;
import com.company.knowledge.entity.Document;
import com.company.knowledge.entity.DocumentCategory;
import com.company.knowledge.entity.User;
import com.company.knowledge.repository.DocumentCategoryRepository;
import com.company.knowledge.repository.DocumentRepository;
import lombok.RequiredArgsConstructor;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.List;
import java.util.UUID;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class DocumentService {

    private static final Logger log = LoggerFactory.getLogger(DocumentService.class);
    private static final List<String> ALLOWED_TYPES = List.of("pdf", "txt", "docx", "doc");

    private final DocumentRepository documentRepository;
    private final DocumentCategoryRepository categoryRepository;
    private final AiServiceClient aiServiceClient;

    @Value("${app.upload.dir}")
    private String uploadDir;

    
    public DocumentResponse uploadDocument(MultipartFile file,
                                           String title,
                                           String description,
                                           String categoryName,
                                           User uploadedBy) throws IOException {

        validateFile(file);

        DocumentCategory category = categoryRepository.findByName(categoryName)
                .orElseThrow(() -> new IllegalArgumentException(
                        "Category not found: " + categoryName));

        String originalFilename = file.getOriginalFilename();
        String fileExtension = getFileExtension(originalFilename);
        String storedFilename = UUID.randomUUID() + "." + fileExtension;

        Path uploadPath = Paths.get(uploadDir);
        Files.createDirectories(uploadPath);
        Path filePath = uploadPath.resolve(storedFilename);
        Files.copy(file.getInputStream(), filePath, StandardCopyOption.REPLACE_EXISTING);

        Document document = Document.builder()
                .title(title)
                .originalFilename(originalFilename)
                .storedFilename(storedFilename)
                .filePath(filePath.toString())
                .fileType(fileExtension)
                .fileSize(file.getSize())
                .category(category)
                .uploadedBy(uploadedBy)
                .status(Document.ProcessingStatus.PENDING)
                .description(description)
                .build();

        document = documentRepository.save(document);

        // Trigger async processing
        processDocumentAsync(document.getId());

        return mapToResponse(document);
    }

    @Async
    public void processDocumentAsync(Long documentId) {
        try {
            Document document = documentRepository.findById(documentId)
                    .orElseThrow(() -> new IllegalArgumentException(
                            "Document not found: " + documentId));

            document.setStatus(Document.ProcessingStatus.PROCESSING);
            documentRepository.save(document);

            int chunksCreated = aiServiceClient.processDocument(documentId, document.getFilePath());

            document.setStatus(Document.ProcessingStatus.PROCESSED);
            document.setTotalChunks(chunksCreated);
            documentRepository.save(document);

            log.info("Document {} processed successfully with {} chunks",
                    documentId, chunksCreated);

        } catch (Exception e) {
            log.error("Failed to process document {}: {}", documentId, e.getMessage(), e);
            documentRepository.findById(documentId).ifPresent(doc -> {
                doc.setStatus(Document.ProcessingStatus.FAILED);
                documentRepository.save(doc);
            });
        }
    }

    public Page<DocumentResponse> getDocumentsForUser(User user, Pageable pageable) {
        String role = user.getRole().name();
        return documentRepository.findAccessibleDocuments(role, pageable)
                .map(this::mapToResponse);
    }

    public DocumentResponse getDocumentById(Long id, User user) {
        Document document = documentRepository.findById(id)
                .orElseThrow(() -> new IllegalArgumentException("Document not found: " + id));

        if (!canAccessDocument(document, user)) {
            throw new SecurityException("Access denied to document: " + id);
        }

        return mapToResponse(document);
    }

    @Transactional
    public void deleteDocument(Long id, User user) {
        Document document = documentRepository.findById(id)
                .orElseThrow(() -> new IllegalArgumentException("Document not found: " + id));

        // Only admin can delete
        if (user.getRole() != User.Role.ADMIN) {
            throw new SecurityException("Only admin can delete documents");
        }

        // Delete file from filesystem
        try {
            Files.deleteIfExists(Paths.get(document.getFilePath()));
        } catch (IOException e) {
            log.warn("Could not delete file: {}", document.getFilePath());
        }

        // Delete from AI service (will cascade delete chunks)
        try {
            aiServiceClient.deleteDocument(id);
        } catch (Exception e) {
            log.warn("Could not delete document from AI service: {}", e.getMessage());
        }

        documentRepository.delete(document);
    }

    public List<DocumentCategory> getAccessibleCategories(User user) {
        return categoryRepository.findAccessibleCategories(user.getRole().name());
    }

    private boolean canAccessDocument(Document document, User user) {
        if (user.getRole() == User.Role.ADMIN) return true;
        String[] accessibleRoles = document.getCategory().getAccessibleRoles();
        for (String role : accessibleRoles) {
            if (role.equals(user.getRole().name())) return true;
        }
        return false;
    }

    private void validateFile(MultipartFile file) {
        if (file.isEmpty()) {
            throw new IllegalArgumentException("File is empty");
        }
        String ext = getFileExtension(file.getOriginalFilename());
        if (!ALLOWED_TYPES.contains(ext.toLowerCase())) {
            throw new IllegalArgumentException(
                    "File type not supported. Allowed: " + ALLOWED_TYPES);
        }
        if (file.getSize() > 50 * 1024 * 1024) {
            throw new IllegalArgumentException("File too large. Maximum size: 50MB");
        }
    }

    private String getFileExtension(String filename) {
        if (filename == null || !filename.contains(".")) return "";
        return filename.substring(filename.lastIndexOf('.') + 1).toLowerCase();
    }

    private DocumentResponse mapToResponse(Document document) {
        return DocumentResponse.builder()
                .id(document.getId())
                .title(document.getTitle())
                .originalFilename(document.getOriginalFilename())
                .fileType(document.getFileType())
                .fileSize(document.getFileSize())
                .categoryName(document.getCategory() != null ?
                        document.getCategory().getName() : null)
                .uploadedBy(document.getUploadedBy().getUsername())
                .status(document.getStatus().name())
                .totalChunks(document.getTotalChunks())
                .description(document.getDescription())
                .createdAt(document.getCreatedAt())
                .build();
    }
}
