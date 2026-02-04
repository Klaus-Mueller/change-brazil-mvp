aws_region       = "us-east-1"
project          = "dinheiro-do-povo-poc2"
env              = "poc2"
owner            = "klaus.mueller@neo4j.com"
instance_type    = "t3.small"
ssh_allowed_cidr = "200.225.115.86/32"


ssh_key_name         = "klaus-dinheiro-do-povo-aws"
artifacts_bucket_name = "klaus-aws-s3" 
allocate_elastic_ip = false
site_domains = ["dinheirodopovo.aura-tools.support.neo4j.com", "www.dinheirodopovo.aura-tools.support.neo4j.com"]
certbot_email = "klaus.mueller@neo4j.com"
existing_elastic_ip_allocation_id = "eipalloc-0792811b0d714573c"