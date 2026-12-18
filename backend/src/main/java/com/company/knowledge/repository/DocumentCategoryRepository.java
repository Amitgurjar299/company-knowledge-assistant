package com.company.knowledge.repository;

import com.company.knowledge.entity.DocumentCategory;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface DocumentCategoryRepository extends JpaRepository<DocumentCategory, Long> {

    Optional<DocumentCategory> findByName(String name);

    @Query(value = "SELECT * FROM document_categories c WHERE :role = ANY(c.accessible_roles)", nativeQuery = true)
    List<DocumentCategory> findAccessibleCategories(@Param("role") String role);
}
