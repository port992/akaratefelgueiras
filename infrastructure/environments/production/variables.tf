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
