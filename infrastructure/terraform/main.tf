# Terraform TEMPLATE — demonstrates hardened cloud architecture patterns.
# Status: INTERFACE_ONLY / TEMPLATE
# This file demonstrates intended cloud architecture but is NOT a complete production deployment.
# For production, implement full networking, IAM, secrets, monitoring, and state backend.
# See docs/PRODUCTION_READINESS.md and README.md for actual deployment status.
# Option B selected: documented template, not claimed as deployable.
terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}
provider "aws" {
  region = var.region
}

variable "region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "db_password" {
  description = "Database master password (supply via secrets manager / tfvars, never commit)"
  type        = string
  sensitive   = true
}

variable "app_security_group_id" {
  description = "Security group ID of the application tier (ECS tasks) allowed to reach Postgres"
  type        = string
}

variable "allowed_ingress_cidrs" {
  description = "Optional extra CIDRs allowed to reach Postgres (defaults to none — app SG only)"
  type        = list(string)
  default     = []
}

# Example: ECS + RDS (PostgreSQL + pgvector) + ElastiCache (Redis) + ALB
# Replace with your org's modules

# Deliberate deletion policy for the database:
# - deletion_protection = true: the instance cannot be destroyed via API accidents.
# - skip_final_snapshot = false: destroying (after unprotecting) always takes a
#   final snapshot, so no data is silently lost. Destroying is a two-step,
#   intentional act.
variable "kms_key_arn" {
  description = "Optional existing KMS key ARN for encryption at rest. If empty, a dedicated CMK is created."
  type        = string
  default     = ""
}

locals {
  # Use the supplied KMS key if provided, otherwise create and use a dedicated CMK.
  kms_key_arn = var.kms_key_arn != "" ? var.kms_key_arn : aws_kms_key.datapilot.arn
}

# Dedicated customer-managed KMS key for encryption at rest (RDS storage,
# backups, and exported log groups). AWS-managed default keys are not used.
resource "aws_kms_key" "datapilot" {
  description             = "DataPilot CMK — RDS storage and CloudWatch log groups"
  deletion_window_in_days = 30
  enable_key_rotation     = true
}

resource "aws_db_instance" "datapilot" {
  identifier        = "datapilot-pg"
  engine            = "postgres"
  engine_version    = "16"
  instance_class    = "db.t3.micro"
  allocated_storage = 20
  db_name           = "datapilot"
  username          = "datapilot"
  password          = var.db_password

  # Network: never expose the database to the public internet.
  publicly_accessible = false
  # Ingress restricted to the application security group (5432 only).
  vpc_security_group_ids = [aws_security_group.rds.id]

  # Security: export PostgreSQL and upgrade logs to CloudWatch.
  enabled_cloudwatch_logs_exports = ["postgresql", "upgrade"]

  # Explicit retention on the exported log streams (default is never-expire).
  # The log groups are pre-created below so retention applies from day one.
  backup_retention_period      = 30
  storage_encrypted            = true
  kms_key_id                   = local.kms_key_arn
  deletion_protection          = true
  skip_final_snapshot          = false
  final_snapshot_identifier    = "datapilot-pg-final"
  performance_insights_enabled = true
  auto_minor_version_upgrade   = true
}

# Restrictive security group for RDS: 5432 from the app tier only, no broad
# CIDR ingress, no egress (databases do not initiate connections).
resource "aws_security_group" "rds" {
  name        = "datapilot-rds"
  description = "DataPilot RDS — ingress 5432 from app tier only, no egress"

  ingress {
    description     = "PostgreSQL from application tier"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [var.app_security_group_id]
  }

  dynamic "ingress" {
    for_each = var.allowed_ingress_cidrs
    content {
      description = "Operator access (explicit opt-in only)"
      from_port   = 5432
      to_port     = 5432
      protocol    = "tcp"
      cidr_blocks = [ingress.value]
    }
  }

  tags = { Name = "datapilot-rds" }
}

# Pre-create the RDS log groups so retention is explicit (RDS-created groups
# default to never expiring, which fails most compliance baselines).
resource "aws_cloudwatch_log_group" "rds_postgresql" {
  name              = "/aws/rds/instance/datapilot-pg/postgresql"
  retention_in_days = 365
  kms_key_id        = local.kms_key_arn
}

resource "aws_cloudwatch_log_group" "rds_upgrade" {
  name              = "/aws/rds/instance/datapilot-pg/upgrade"
  retention_in_days = 365
  kms_key_id        = local.kms_key_arn
}

output "db_endpoint" { value = aws_db_instance.datapilot.endpoint }
output "db_logging" { value = "enabled: postgresql, upgrade logs exported to CloudWatch (365d retention)" }
output "db_deletion_policy" {
  value = "deletion_protection on; destroy requires unprotecting and takes a final snapshot"
}
