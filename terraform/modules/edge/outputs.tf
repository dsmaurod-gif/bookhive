output "cloudfront_dominio" {
  description = "Dominio público de CloudFront (la entrada de BookHive)"
  value       = aws_cloudfront_distribution.borde.domain_name
}

output "waf_nombre" {
  description = "Nombre de la ACL del WAF"
  value       = aws_wafv2_web_acl.borde.name
}

output "cloudfront_zona_id" {
  description = "ID de zona alojada de la distribución (para el registro alias de Route 53)"
  value       = aws_cloudfront_distribution.borde.hosted_zone_id
}