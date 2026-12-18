terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  # Remote, locked state for teams (create the bucket once, then uncomment):
  # backend "s3" {
  #   bucket       = "my-tf-state-bucket"
  #   key          = "sa-skills-labs/webhooks/dev.tfstate"
  #   region       = "eu-west-2"
  #   use_lockfile = true
  # }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { environment = "dev", owner = var.owner }
  }
}

variable "region" {
  type    = string
  default = "eu-west-2" # London
}

variable "owner" {
  type    = string
  default = "phil"
}

module "webhooks" {
  source     = "../../modules/webhook_pipeline"
  name       = "sa-webhooks-dev"
  source_dir = "${path.root}/../../../src"
}

output "webhook_base_url" {
  value = module.webhooks.webhook_base_url
}

output "landing_bucket" {
  value = module.webhooks.landing_bucket
}

output "webhook_secret_arn" {
  value = module.webhooks.webhook_secret_arn
}
