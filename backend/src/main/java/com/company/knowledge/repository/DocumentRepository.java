package com.company.knowledge.repository;

import com.company.knowledge.entity.Document;
import com.company.knowledge.entity.User;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface DocumentRepository extends JpaRepository<Document, Long> {

    Page<Document> findByUploadedBy(User user, Pageable pageable);

    @Query("SELECT d FROM Document d WHERE d.category.name IN :categoryNames")
    Page<Document> findByCategoryNames(@Param("categoryNames") List<String> categoryNames, Pageable pageable);

    @Query(value = "SELECT d.* FROM documents d JOIN document_categories c ON d.category_id = c.id WHERE :role = ANY(c.accessible_roles)", countQuery = "SELECT count(*) FROM documents d JOIN document_categories c ON d.category_id = c.id WHERE :role = ANY(c.accessible_roles)", nativeQuery = true)
    Page<Document> findAccessibleDocuments(@Param("role") String role, Pageable pageable);

    @Query(value = "SELECT d.* FROM documents d JOIN document_categories c ON d.category_id = c.id WHERE :role = ANY(c.accessible_roles) AND d.status = 'PROCESSED'", nativeQuery = true)
    List<Document> findProcessedAccessibleDocuments(@Param("role") String role);

    List<Document> findByStatus(Document.ProcessingStatus status);
}
