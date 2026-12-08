variable "proyecto" {
  description = "Nombre del proyecto"
  type        = string
}

variable "entorno" {
  description = "Entorno: dev o prod"
  type        = string
}

variable "dominio" {
  description = "Dominio base cuya zona alojada ya existe en Route 53 (la crea terraform/dominio)"
  type        = string
}

variable "nombre_sitio" {
  description = "Nombre público del sitio (certificado de CloudFront), por ejemplo dev.bookhivegrupo7.xyz"
  type        = string
}

variable "nombre_origen" {
  description = "Nombre con el que CloudFront llama al ALB (certificado del ALB), por ejemplo origen-dev.bookhivegrupo7.xyz"
  type        = string
}