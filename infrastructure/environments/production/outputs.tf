output "production_inventory" {
  description = "Read-only inventory of the existing AKF repository and its Pages configuration."
  value = {
    repository     = data.github_repository.akf.full_name
    default_branch = data.github_repository.akf.default_branch
    visibility     = data.github_repository.akf.visibility
    pages = {
      custom_domain  = data.github_repository_pages.akf.cname
      url            = data.github_repository_pages.akf.html_url
      build_type     = data.github_repository_pages.akf.build_type
      https_enforced = data.github_repository_pages.akf.https_enforced
      public         = data.github_repository_pages.akf.public
    }
  }
}
