variable "region" {
  description = "Región de trabajo del equipo (Route 53 es global; se usa para el estado y el proveedor)"
  type        = string
  default     = "us-east-2"
}

variable "proyecto" {
  description = "Nombre del proyecto, usado en las etiquetas"
  type        = string
  default     = "bookhive"
}

variable "dominio" {
  description = "Dominio propio comprado para BookHive (por ejemplo bookhivegrupo7.xyz)"
  type        = string
}