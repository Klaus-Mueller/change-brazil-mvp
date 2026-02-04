output "public_ip" {
  value       = (var.existing_elastic_ip_allocation_id != "" || var.allocate_elastic_ip) ? aws_eip_association.app[0].public_ip : aws_instance.app.public_ip
  description = "Public IP for initial access. Uses Elastic IP if allocate_elastic_ip=true or existing_elastic_ip_allocation_id is set."
}

output "instance_id" {
  value       = aws_instance.app.id
  description = "EC2 instance id (useful for SSM)."
}

output "site_url" {
  value       = length(var.site_domains) > 0 ? "https://${var.site_domains[0]}" : "http://${(var.existing_elastic_ip_allocation_id != "" || var.allocate_elastic_ip) ? aws_eip_association.app[0].public_ip : aws_instance.app.public_ip}"
  description = "Site URL. Uses https://<first domain> when site_domains is set; otherwise http://<ip>."
}

output "elastic_ip_allocation_id" {
  value       = var.existing_elastic_ip_allocation_id != "" ? var.existing_elastic_ip_allocation_id : (var.allocate_elastic_ip ? aws_eip.app[0].id : "")
  description = "Elastic IP allocation id in use (empty if no EIP is used)."
}

output "artifacts_bucket" {
  value       = var.artifacts_bucket_name
  description = "S3 bucket for deploy artifacts (frontend/backend)."
}

output "artifacts_frontend_prefix" {
  value       = "frontend/"
  description = "Recommended S3 prefix for frontend artifacts."
}

output "artifacts_backend_prefix" {
  value       = "backend/"
  description = "Recommended S3 prefix for backend artifacts."
}

output "ssh_command" {
  value       = var.ssh_key_name != "" ? "ssh -i infra/terraform/key/<YOUR_KEY.pem> ubuntu@${aws_instance.app.public_ip}" : ""
  description = "Convenience SSH command (requires ssh_allowed_cidr to be set and your private key file stored locally)."
}

output "site_domains" {
  value       = var.site_domains
  description = "Configured DNS names for the site (used by nginx/certbot)."
}


