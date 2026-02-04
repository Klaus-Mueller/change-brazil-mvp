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

variable "allocate_elastic_ip" {
  type        = bool
  description = "If true, allocate and associate an Elastic IP to the EC2 instance (stable IP). Terraform destroy will release it."
  default     = false
}

variable "existing_elastic_ip_allocation_id" {
  type        = string
  description = "Optional: existing Elastic IP allocation id (e.g. eipalloc-xxxxxxxx). If set, Terraform will associate this EIP to the instance instead of allocating a new one."
  default     = ""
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
  description = "S3 bucket name for deploy artifacts (frontend/backend). For restricted AWS users, create this bucket manually and pass the name here."
  default     = ""
}

variable "frontend_zip_key" {
  type        = string
  description = "S3 object key for the frontend build zip (must unzip to index.html + assets/ at root)."
  default     = "frontend/dist.zip"
}

variable "backend_zip_key" {
  type        = string
  description = "S3 object key for the backend zip (must contain requirements.txt and src/)."
  default     = "backend/backend.zip"
}

variable "backend_env_key" {
  type        = string
  description = "S3 object key for backend env file (downloaded to /etc/dinheiro-do-povo/backend.env)."
  default     = "backend/backend.env"
}

variable "site_domains" {
  type        = list(string)
  description = "Public DNS names for the site (used by nginx server_name + certbot). Leave empty to keep HTTP-only on IP."
  default     = []
}

variable "enable_https" {
  type        = bool
  description = "If true and site_domains is non-empty, user_data will attempt to run certbot automatically at boot (requires DNS A record already pointing to this instance)."
  default     = true
}

variable "certbot_email" {
  type        = string
  description = "Email used by Let's Encrypt / Certbot (required if enable_https=true and site_domains is non-empty)."
  default     = ""
}

variable "existing_vpc_id" {
  type        = string
  description = "Optional: reuse an existing VPC (provide VPC id). When set, Terraform will NOT create VPC/IGW/subnet/route table."
  default     = ""
}

variable "existing_public_subnet_id" {
  type        = string
  description = "Optional: public subnet id inside existing_vpc_id. Required when existing_vpc_id is set."
  default     = ""
}


