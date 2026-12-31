variable "state_encryption_passphrase" {
  description = "Passphrase for local state and saved plan encryption, injected outside Git."
  type        = string
  sensitive   = true
  nullable    = false

  validation {
    condition     = length(var.state_encryption_passphrase) >= 32
    error_message = "Use an independently generated passphrase of at least 32 characters."
  }
}

variable "cloudflare_account_id" {
  description = "Cloudflare account identifier for the AKF DNS zone."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-fA-F0-9]{32}$", var.cloudflare_account_id))
    error_message = "Use the 32-character Cloudflare Account ID."
  }
}
