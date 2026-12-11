output "certificado_cloudfront_arn" {
  description = "ARN del certificado de CloudFront (us-east-1), ya validado por DNS"
  value       = aws_acm_certificate_validation.cloudfront.certificate_arn
}

output "certificado_alb_arn" {
  description = "ARN del certificado del ALB (regional), ya validado por DNS"
  value       = aws_acm_certificate_validation.alb.certificate_arn
}

output "zona_id" {
  description = "ID de la zona alojada de Route 53 del dominio"
  value       = data.aws_route53_zone.principal.zone_id
}