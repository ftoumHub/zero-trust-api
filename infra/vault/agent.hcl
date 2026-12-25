# Configuration commune aux agents. Chacun sert un seul service, désigné par la variable SERVICE.
vault {
  address = "https://vault:8200"
  ca_cert = "/bootstrap/ca.crt"
}

auto_auth {
  method "approle" {
    config = {
      role_id_file_path                   = "/bootstrap/role-id"
      secret_id_file_path                 = "/bootstrap/secret-id"
      remove_secret_id_file_after_reading = true # identifiant à usage unique
    }
  }
}

template_config {
  # Renouvellement à mi-vie : l'ancien certificat reste valable le temps que tout le monde passe au nouveau.
  lease_renewal_threshold = 0.5
}

template {
  source      = "/vault/config/certificate.ctmpl"
  destination = "/certs/service.crt"
  perms       = "0640"
  backup      = false
}
