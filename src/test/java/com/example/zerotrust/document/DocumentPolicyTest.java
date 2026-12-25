package com.example.zerotrust.document;

import static org.assertj.core.api.Assertions.assertThat;

import com.example.zerotrust.document.DocumentPolicy.Action;
import java.time.Instant;
import java.util.ArrayList;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.core.io.FileSystemResource;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.jdbc.datasource.init.ResourceDatabasePopulator;

class DocumentPolicyTest {

    /** Le filtre SQL de la liste et la règle Java doivent donner le même résultat dans tous les cas. */
    @Test
    void sqlFilterMatchesPolicy() {
        var dataSource = new DriverManagerDataSource("jdbc:h2:mem:policy;MODE=PostgreSQL;DB_CLOSE_DELAY=-1", "sa", "");
        new ResourceDatabasePopulator(new FileSystemResource("infra/schema.sql")).execute(dataSource);
        var repository = new DocumentRepository(JdbcClient.create(dataSource));

        var departments = new String[] {"finance", "it", null};
        var documents = new ArrayList<Document>();
        for (var classification : Classification.values()) {
            for (var owner : new String[] {"alice", "bob"}) {
                for (var department : departments) {
                    var d = new Document(UUID.randomUUID(), "t", "c", classification, owner, department, 0, Instant.EPOCH);
                    repository.insert(d);
                    documents.add(d);
                }
            }
        }

        for (var clearance : Classification.values()) {
            for (var id : new String[] {"alice", "carol"}) {
                for (var department : departments) {
                    var subject = new Subject(id, department, clearance);
                    assertThat(repository.findReadable(subject, 100, 0)).as("%s", subject)
                            .containsExactlyInAnyOrderElementsOf(documents.stream()
                                    .filter(d -> DocumentPolicy.denialReason(subject, Action.READ, d) == null).toList());
                }
            }
        }
    }

    @Test
    void ownerLosesAccessWhenClearanceIsLowered() {
        var document = new Document(UUID.randomUUID(), "t", "c", Classification.CONFIDENTIAL, "alice", "finance", 0, Instant.EPOCH);
        var alice = new Subject("alice", "finance", Classification.INTERNAL);
        for (var action : Action.values()) {
            assertThat(DocumentPolicy.denialReason(alice, action, document)).isEqualTo("insufficient-clearance");
        }
    }
}
