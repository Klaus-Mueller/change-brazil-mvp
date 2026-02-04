data "aws_ami" "ubuntu_2204" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

resource "aws_instance" "app" {
  ami                         = data.aws_ami.ubuntu_2204.id
  instance_type               = var.instance_type
  subnet_id                   = var.existing_public_subnet_id != "" ? var.existing_public_subnet_id : aws_subnet.public_a[0].id
  vpc_security_group_ids      = [aws_security_group.web.id]
  iam_instance_profile        = aws_iam_instance_profile.ec2_profile.name
  associate_public_ip_address = true
  key_name                    = var.ssh_key_name != "" ? var.ssh_key_name : null

  user_data = templatefile("${path.module}/user_data.sh", {
    artifacts_bucket_name = var.artifacts_bucket_name
    frontend_zip_key      = var.frontend_zip_key
    backend_zip_key       = var.backend_zip_key
    backend_env_key       = var.backend_env_key
    site_domains          = join(" ", var.site_domains)
    certbot_domains_args  = join(" ", formatlist("-d %s", var.site_domains))
    certbot_email         = var.certbot_email
    enable_https          = var.enable_https
  })

  lifecycle {
    precondition {
      condition     = var.existing_vpc_id == "" || var.existing_public_subnet_id != ""
      error_message = "When existing_vpc_id is set, you must also set existing_public_subnet_id (a public subnet in that VPC)."
    }
  }

  root_block_device {
    volume_size = 30
    volume_type = "gp3"
  }

  tags = merge(local.tags, { Name = "${var.project}-${var.env}-app" })
}

resource "aws_eip" "app" {
  count  = (var.allocate_elastic_ip && var.existing_elastic_ip_allocation_id == "") ? 1 : 0
  domain = "vpc"
  tags   = merge(local.tags, { Name = "${var.project}-${var.env}-eip" })
}

resource "aws_eip_association" "app" {
  count         = (var.allocate_elastic_ip || var.existing_elastic_ip_allocation_id != "") ? 1 : 0
  instance_id   = aws_instance.app.id
  allocation_id = var.existing_elastic_ip_allocation_id != "" ? var.existing_elastic_ip_allocation_id : aws_eip.app[0].id
}


