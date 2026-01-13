output "public_ip" {
  value       = aws_instance.app.public_ip
  description = "Public IP for initial access (domain comes later)."
}

output "instance_id" {
  value       = aws_instance.app.id
  description = "EC2 instance id (useful for SSM)."
}

output "site_url" {
  value       = "http://${aws_instance.app.public_ip}"
  description = "Initial site URL (HTTP)."
}

output "artifacts_bucket" {
  value       = aws_s3_bucket.artifacts.bucket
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


