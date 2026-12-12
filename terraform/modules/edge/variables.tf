variable "proyecto" {
  description = "Nombre corto del proyecto"
  type        = string
}

variable "entorno" {
  description = "Entorno de despliegue"
  type        = string
}

variable "region" {
  description = "Región donde están el bucket, la API y el ALB"
  type        = string
}

variable "bucket_app" {
  description = "Nombre del bucket S3 con la app web"
  type        = string
}

variable "api_url" {
  description = "URL base de la API (invoke_url de la etapa de API Gateway)"
  type        = string
}

variable "nombre_sitio" {
  description = "Nombre público del sitio (alias de CloudFront)"
  type        = string
}

variable "nombre_origen" {
  description = "Nombre con el que CloudFront llama al ALB; coincide con el certificado del ALB"
  type        = string
}

variable "certificado_arn" {
  description = "ARN del certificado de ACM en us-east-1 para CloudFront"
  type        = string
}