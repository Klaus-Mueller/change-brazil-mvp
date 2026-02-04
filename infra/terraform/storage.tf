#
# Artifacts bucket (existing)
# ---------------------------
# This project expects you to provide an already-created bucket via:
#
#   artifacts_bucket_name = "klaus-aws-s3"
#
# This avoids requiring s3:CreateBucket permissions for the Terraform runner.
#
# Note: bucket security configuration (SSE, public access block, etc.) should be
# applied out-of-band (or re-introduce managed resources here if you have perms).
#


