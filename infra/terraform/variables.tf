variable "aws_region" {
  type        = string
  description = "AWS region"
  default     = "us-east-1"
}

variable "project" {
  type        = string
  description = "Tag Project"
  default     = "dinheiro-do-povo"
}

variable "env" {
  type        = string
  description = "Tag Env"
  default     = "poc"
}

variable "owner" {
  type        = string
  description = "Tag Owner (email/username)"
  default     = ""
}

variable "instance_type" {
  type        = string
  description = "EC2 instance type"
  default     = "t3.small"
}

variable "ssh_allowed_cidr" {
  type        = string
  description = "Optional CIDR allowed for SSH (22). Leave empty to not open SSH."
  default     = ""
}

variable "ssh_key_name" {
  type        = string
  description = "Optional EC2 Key Pair name (must exist in the selected aws_region) to enable SSH key auth. Leave empty to disable SSH key association."
  default     = ""
}

variable "artifacts_bucket_name" {
  type        = string
  description = "Optional S3 bucket name for deploy artifacts (frontend/backend). If empty, Terraform will create a unique bucket with a prefix."
  default     = ""
}

variable "ingest_api_key" {
  type        = string
  description = "INGEST_API_KEY env var on the server (protects ingestion endpoints)"
  sensitive   = true
}

variable "aura_neo4j_uri" {
  type        = string
  description = "NEO4J_URI (AuraDB), e.g. neo4j+s://xxxx.databases.neo4j.io"
  sensitive   = true
}

variable "aura_neo4j_user" {
  type        = string
  description = "NEO4J_USER (AuraDB)"
  sensitive   = true
}

variable "aura_neo4j_password" {
  type        = string
  description = "NEO4J_PASSWORD (AuraDB)"
  sensitive   = true
}


