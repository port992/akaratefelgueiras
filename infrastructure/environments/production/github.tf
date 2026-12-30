# Inventory only. These data sources read the existing repository and Pages
# configuration; this root does not own or create any external resource.
data "github_repository" "akf" {
  full_name = "${local.github_owner}/${local.repository_name}"
}

data "github_repository_pages" "akf" {
  repository = local.repository_name

  lifecycle {
    postcondition {
      condition     = self.build_type == "workflow"
      error_message = "GitHub Pages must use the existing GitHub Actions workflow."
    }

    postcondition {
      condition     = self.cname == local.site_domain
      error_message = "The observed Pages custom domain does not match the AKF production domain."
    }
  }
}
