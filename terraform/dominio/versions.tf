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
    region       = "us-east-2"
    use_lockfile = true
    encrypt      = true
  }
}

# Proveedor por defecto: región de despliegue (Route 53 es global)
provider "aws" {
  region = "us-east-2"

  default_tags {
    tags = {
      Proyecto  = "bookhive"
      Entorno   = "compartido"
      ManagedBy = "terraform"
    }
  }
}

# Alias: el log de consultas DNS de Route 53 debe estar en us-east-1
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