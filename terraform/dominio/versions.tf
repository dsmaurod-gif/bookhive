terraform {
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }

  backend "s3" {
    key          = "bookhive/dominio/terraform.tfstate" # estado propio, separado del de dev
    use_lockfile = true
    encrypt      = true
  }
}

provider "aws" {
  alias  = "virginia"
  region = "us-east-1"

  default_tags {
    tags = {
      Proyecto  = "bookhive"
      Entorno   = "compartido"
      ManagedBy = "terraform"
    }
  }
}