resource "aws_vpc" "main" {
  count = var.existing_vpc_id == "" ? 1 : 0
  cidr_block           = "10.20.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = merge(local.tags, { Name = "${var.project}-${var.env}-vpc" })
}

resource "aws_internet_gateway" "igw" {
  count  = var.existing_vpc_id == "" ? 1 : 0
  vpc_id = aws_vpc.main[0].id
  tags   = merge(local.tags, { Name = "${var.project}-${var.env}-igw" })
}

resource "aws_subnet" "public_a" {
  count                   = var.existing_vpc_id == "" ? 1 : 0
  vpc_id                  = aws_vpc.main[0].id
  cidr_block              = "10.20.1.0/24"
  availability_zone       = "${var.aws_region}a"
  map_public_ip_on_launch = true

  tags = merge(local.tags, { Name = "${var.project}-${var.env}-public-a" })
}

resource "aws_route_table" "public" {
  count  = var.existing_vpc_id == "" ? 1 : 0
  vpc_id = aws_vpc.main[0].id
  tags   = merge(local.tags, { Name = "${var.project}-${var.env}-public-rt" })
}

resource "aws_route" "public_default" {
  count                  = var.existing_vpc_id == "" ? 1 : 0
  route_table_id         = aws_route_table.public[0].id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.igw[0].id
}

resource "aws_route_table_association" "public_a" {
  count          = var.existing_vpc_id == "" ? 1 : 0
  subnet_id      = aws_subnet.public_a[0].id
  route_table_id = aws_route_table.public[0].id
}


