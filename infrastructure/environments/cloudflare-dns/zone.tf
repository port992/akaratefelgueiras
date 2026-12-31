# Only the pending Cloudflare zone. No DNS records, domain registration,
# nameserver delegation, DNSSEC, redirects, routes or paid subscriptions.
resource "cloudflare_zone" "akf" {
  account = {
    id = var.cloudflare_account_id
  }
  name = "akaratefelgueiras.pt"
  type = "full"

  lifecycle {
    prevent_destroy = true
  }
}
