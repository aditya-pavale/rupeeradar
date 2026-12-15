terraform {
  required_providers { aws = { source = "hashicorp/aws", version = "~> 5.0" } }
}
variable "region" { default = "ap-south-1" }
variable "my_ip_cidr" { description = "Your IP in CIDR form, e.g. 1.2.3.4/32 (SSH + API access)" }
variable "jwt_secret" { sensitive = true }
variable "db_password" { sensitive = true }
provider "aws" { region = var.region }

data "aws_ami" "al2023" {
  most_recent = true
  owners      = ["amazon"]
  filter {
    name   = "name"
    values = ["al2023-ami-2023*-x86_64"]
  }
}

resource "aws_s3_bucket" "data" { bucket_prefix = "rupeeradar-data-" }
resource "aws_s3_bucket_public_access_block" "data" {
  bucket                  = aws_s3_bucket.data.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_server_side_encryption_configuration" "data" {
  bucket = aws_s3_bucket.data.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_security_group" "api" {
  name_prefix = "rupeeradar-"
  ingress {
    from_port   = 8000
    to_port     = 8000
    protocol    = "tcp"
    cidr_blocks = [var.my_ip_cidr]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "app" {
  ami                    = data.aws_ami.al2023.id
  instance_type          = "t3.micro" # free-tier eligible
  vpc_security_group_ids = [aws_security_group.api.id]
  metadata_options {
    http_tokens = "required" # IMDSv2 only
  }
  root_block_device {
    encrypted = true
  }
  user_data = <<-EOT
    #!/bin/bash
    dnf install -y docker git
    systemctl enable --now docker
    mkdir -p /usr/local/lib/docker/cli-plugins
    curl -SL https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64 -o /usr/local/lib/docker/cli-plugins/docker-compose
    chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
    # clone repo, write .env from the variables, then: docker compose up -d
  EOT
  tags      = { Name = "rupeeradar" }
}
output "api_url" { value = "http://${aws_instance.app.public_ip}:8000" }
output "bucket" { value = aws_s3_bucket.data.id }
