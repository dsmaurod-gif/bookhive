locals {
  nombre_sitio  = "${var.entorno}.${var.dominio}"
  nombre_origen = "origen-${var.entorno}.${var.dominio}"
}

module "certificados" {
  source = "./modules/certificados"

  providers = {
    aws.virginia = aws.virginia
  }

  proyecto      = var.proyecto
  entorno       = var.entorno
  dominio       = var.dominio
  nombre_sitio  = local.nombre_sitio
  nombre_origen = local.nombre_origen
}