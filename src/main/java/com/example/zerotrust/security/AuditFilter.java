package com.example.zerotrust.security;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.filter.OncePerRequestFilter;

/** Trace chaque requête, acceptée ou refusée : qui, depuis quelle application, quoi, quel résultat. */
class AuditFilter extends OncePerRequestFilter {

    private static final Logger AUDIT = LoggerFactory.getLogger("AUDIT");

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        // Généré ici : un identifiant fourni par l'appelant ne serait pas digne de confiance.
        String requestId = UUID.randomUUID().toString();
        MDC.put("requestId", requestId);
        response.setHeader("X-Request-Id", requestId);
        boolean completed = false;
        try {
            chain.doFilter(request, response);
            completed = true;
        } finally {
            var auth = SecurityContextHolder.getContext().getAuthentication();
            AUDIT.atInfo()
                    .addKeyValue("subject", auth == null ? "-" : auth.getName())
                    .addKeyValue("workload", String.valueOf(request.getAttribute(WorkloadFilter.SPIFFE_ID)))
                    .addKeyValue("method", request.getMethod())
                    .addKeyValue("path", request.getRequestURI())
                    .addKeyValue("status", completed ? response.getStatus() : 500)
                    .log("request");
            MDC.remove("requestId");
        }
    }
}
