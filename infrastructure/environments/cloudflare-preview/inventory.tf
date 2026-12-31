locals {
  worker_name = jsondecode(file("${path.module}/../../deployment/cloudflare/wrangler.json")).name
}

# Read metadata, even before the preview exists. Wrangler owns deployments;
# OpenTofu must not upload scripts/assets or create an overlapping resource.
data "cloudflare_workers_scripts" "account" {
  account_id = var.cloudflare_account_id
}

output "preview_inventory" {
  description = "Whether Wrangler has deployed the AKF preview Worker."
  value = {
    worker_name = local.worker_name
    exists      = contains([for worker in data.cloudflare_workers_scripts.account.result : worker.id], local.worker_name)
  }
}
