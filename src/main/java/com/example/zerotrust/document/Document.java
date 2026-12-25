package com.example.zerotrust.document;

import java.time.Instant;
import java.util.UUID;

public record Document(UUID id, String title, String content, Classification classification,
                       String ownerId, String department, long version, Instant updatedAt) {}
