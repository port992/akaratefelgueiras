output "dns_zone" {
  description = "Cloudflare zone ID, assigned nameservers and activation status."
  value = {
    id          = cloudflare_zone.akf.id
    name        = cloudflare_zone.akf.name
    nameservers = cloudflare_zone.akf.name_servers
    status      = cloudflare_zone.akf.status
  }
}
