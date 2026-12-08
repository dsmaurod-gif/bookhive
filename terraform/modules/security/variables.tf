variable "proyecto" {
  description = "Nombre del proyecto"
  type        = string
}

variable "entorno" {
  description = "Entorno: dev o prod"
  type        = string
}

variable "vpc_id" {
  description = "VPC donde se crean los grupos de seguridad"
  type        = string
}

variable "puerto_app" {
  description = "Puerto en el que escucha EC2 Sync"
  type        = number
  default     = 3000
}

variable "region" {
  description = "Región de AWS (para buscar las listas de prefijos de S3 y DynamoDB)"
  type        = string
}

variable "vpc_cidr" {
  description = "Rango de direcciones de la VPC (destino de los VPC endpoints de interfaz)"
  type        = string
}