# OpenTofu-native encryption. No plaintext fallback, because this root has
# no pre-existing state to migrate.
terraform {
  encryption {
    key_provider "pbkdf2" "production" {
      passphrase = var.state_encryption_passphrase
    }

    method "aes_gcm" "production" {
      keys = key_provider.pbkdf2.production
    }

    state {
      method   = method.aes_gcm.production
      enforced = true
    }

    plan {
      method   = method.aes_gcm.production
      enforced = true
    }
  }
}
