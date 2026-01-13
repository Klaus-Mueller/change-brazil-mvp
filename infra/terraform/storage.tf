resource "aws_s3_bucket" "artifacts" {
  bucket        = var.artifacts_bucket_name != "" ? var.artifacts_bucket_name : null
  bucket_prefix = var.artifacts_bucket_name == "" ? "${var.project}-${var.env}-artifacts-" : null

  # POC convenience: allows 'terraform destroy' to clean up even if artifacts were uploaded.
  force_destroy = true

  tags = merge(local.tags, { Name = "${var.project}-${var.env}-artifacts" })
}

resource "aws_s3_bucket_public_access_block" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "artifacts" {
  bucket = aws_s3_bucket.artifacts.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}


