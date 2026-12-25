package com.example.zerotrust.document;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

@Repository
class DocumentRepository {

    private static final RowMapper<Document> MAPPER = (rs, n) -> new Document(
            rs.getObject("id", UUID.class), rs.getString("title"), rs.getString("content"),
            Classification.valueOf(rs.getString("classification")), rs.getString("owner_id"),
            rs.getString("department"), rs.getLong("version"),
            rs.getObject("updated_at", OffsetDateTime.class).toInstant());

    private final JdbcClient jdbc;

    DocumentRepository(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    Optional<Document> find(UUID id) {
        return jdbc.sql("select * from documents where id = :id").param("id", id).query(MAPPER).optional();
    }

    /** Traduction SQL de DocumentPolicy (READ) ; DocumentPolicyTest vérifie que les deux concordent. */
    List<Document> findReadable(Subject subject, int limit, long offset) {
        return jdbc.sql("""
                        select * from documents
                        where classification in (:cleared)
                          and (owner_id = :subject or classification <> 'CONFIDENTIAL' or department = :department)
                        order by updated_at desc, id
                        limit :limit offset :offset
                        """)
                .param("cleared", DocumentPolicy.clearedFor(subject).stream().map(Enum::name).toList())
                .param("subject", subject.id())
                .param("department", subject.department(), java.sql.Types.VARCHAR)
                .param("limit", limit)
                .param("offset", offset)
                .query(MAPPER).list();
    }

    void insert(Document d) {
        jdbc.sql("""
                        insert into documents (id, title, content, classification, owner_id, department, version, updated_at)
                        values (:id, :title, :content, :classification, :owner, :department, :version, :updatedAt)
                        """)
                .param("id", d.id()).param("title", d.title()).param("content", d.content())
                .param("classification", d.classification().name()).param("owner", d.ownerId())
                .param("department", d.department(), java.sql.Types.VARCHAR).param("version", d.version())
                .param("updatedAt", d.updatedAt().atOffset(ZoneOffset.UTC))
                .update();
    }

    /** N'écrit que si le document est encore dans la version sur laquelle la décision d'accès a porté. */
    boolean update(Document d, long expectedVersion) {
        return jdbc.sql("""
                        update documents set title = :title, content = :content, classification = :classification,
                               version = :version, updated_at = :updatedAt
                        where id = :id and version = :expected
                        """)
                .param("title", d.title()).param("content", d.content())
                .param("classification", d.classification().name()).param("version", d.version())
                .param("updatedAt", d.updatedAt().atOffset(ZoneOffset.UTC))
                .param("id", d.id()).param("expected", expectedVersion)
                .update() == 1;
    }

    boolean delete(UUID id, long expectedVersion) {
        return jdbc.sql("delete from documents where id = :id and version = :expected")
                .param("id", id).param("expected", expectedVersion).update() == 1;
    }
}
