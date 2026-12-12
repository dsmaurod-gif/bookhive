# El sitio apunta a CloudFront.
resource "aws_route53_record" "sitio" {
  zone_id = module.certificados.zona_id
  name    = local.nombre_sitio
  type    = "A"

  alias {
    name                   = module.edge.cloudfront_dominio
    zone_id                = module.edge.cloudfront_zona_id
    evaluate_target_health = false
  }
}

# El nombre con el que CloudFront llama al ALB apunta al ALB.
resource "aws_route53_record" "origen" {
  zone_id = module.certificados.zona_id
  name    = local.nombre_origen
  type    = "A"

  alias {
    name                   = module.compute.alb_dns_name
    zone_id                = module.compute.alb_zone_id
    evaluate_target_health = true
  }
}