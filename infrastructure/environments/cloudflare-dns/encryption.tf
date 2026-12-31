# OpenTofu-native encryption. No plaintext fallback, because this root has
# no pre-existing state to migrate.
terraform {
  encryption {
    key_provider "pbkdf2" "dns" {
      passphrase = var.state_encryption_passphrase
    }

    method "aes_gcm" "dns" {
      keys = key_provider.pbkdf2.dns
    }

    state {
      method   = method.aes_gcm.dns
      enforced = true
    }

    plan {
      method   = method.aes_gcm.dns
      enforced = true
    }
  }
}
