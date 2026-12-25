package com.example.zerotrust.security;

import com.example.zerotrust.security.ZeroTrustProperties.Workload;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.security.cert.CertificateParsingException;
import java.security.cert.X509Certificate;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * Identifie l'application appelante par son certificat mTLS. Être signé par la CA ne suffit pas :
 * l'identité doit aussi figurer dans la liste blanche.
 */
class WorkloadFilter extends OncePerRequestFilter {

    static final String WORKLOAD = WorkloadFilter.class.getName() + ".workload";
    static final String SPIFFE_ID = WorkloadFilter.class.getName() + ".spiffeId";
    private static final int SAN_URI = 6;

    private final Map<String, Workload> allowed;

    WorkloadFilter(List<Workload> workloads) {
        this.allowed = workloads.stream().collect(Collectors.toMap(Workload::spiffeId, Function.identity()));
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {
        String spiffeId = spiffeId(request);
        request.setAttribute(SPIFFE_ID, spiffeId);
        Workload workload = spiffeId == null ? null : allowed.get(spiffeId);
        if (workload == null) {
            response.setStatus(HttpServletResponse.SC_FORBIDDEN);
            return;
        }
        request.setAttribute(WORKLOAD, workload);
        chain.doFilter(request, response);
    }

    /** Un certificat SPIFFE porte exactement un SAN de type URI ; tout autre cas est rejeté. */
    private static String spiffeId(HttpServletRequest request) {
        if (!(request.getAttribute("jakarta.servlet.request.X509Certificate") instanceof X509Certificate[] chain)
                || chain.length == 0) {
            return null;
        }
        try {
            var sans = chain[0].getSubjectAlternativeNames();
            if (sans == null) {
                return null;
            }
            var uris = sans.stream().filter(san -> san.get(0).equals(SAN_URI)).map(san -> (String) san.get(1)).toList();
            return uris.size() == 1 ? uris.getFirst() : null;
        } catch (CertificateParsingException e) {
            return null;
        }
    }
}
