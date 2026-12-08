output "zona_id" {
  description = "ID de la zona alojada, para las políticas IAM y los demás módulos"
  value       = aws_route53_zone.principal.zone_id
}

output "nameservers" {
  description = "Los 4 nameservers que se pegan en el registrador"
  value       = aws_route53_zone.principal.name_servers
}