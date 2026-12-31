# OpenTofu-native encryption. No plaintext fallback, because this root has
# no pre-existing state to migrate.
terraform {
  encryption {
    key_provider "pbkdf2" "preview" {
      passphrase = var.state_encryption_passphrase
    }

    method "aes_gcm" "preview" {
      keys = key_provider.pbkdf2.preview
    }

    state {
      method   = method.aes_gcm.preview
      enforced = true
    }

    plan {
      method   = method.aes_gcm.preview
      enforced = true
    }
  }
}
