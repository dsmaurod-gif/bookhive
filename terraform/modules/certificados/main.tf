# La zona alojada la crea terraform/dominio y no se destruye con dev: aquí solo se busca por nombre.
data "aws_route53_zone" "principal" {
  name         = var.dominio
  private_zone = false
}

# ---- Certificado para CloudFront (debe estar en us-east-1) -----------------------------------
resource "aws_acm_certificate" "cloudfront" {
  provider          = aws.virginia
  domain_name       = var.nombre_sitio
  validation_method = "DNS"

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_route53_record" "validacion_cloudfront" {
  for_each = {
    for opcion in aws_acm_certificate.cloudfront.domain_validation_options : opcion.domain_name => {
      nombre = opcion.resource_record_name
      tipo   = opcion.resource_record_type
      valor  = opcion.resource_record_value
    }
  }

  zone_id         = data.aws_route53_zone.principal.zone_id
  name            = each.value.nombre
  type            = each.value.tipo
  ttl             = 60
  records         = [each.value.valor]
  allow_overwrite = true
}

resource "aws_acm_certificate_validation" "cloudfront" {
  provider                = aws.virginia
  certificate_arn         = aws_acm_certificate.cloudfront.arn
  validation_record_fqdns = [for registro in aws_route53_record.validacion_cloudfront : registro.fqdn]
}

# ---- Certificado para el ALB (misma región que el ALB: us-east-2) -----------------------------
resource "aws_acm_certificate" "alb" {
  domain_name       = var.nombre_origen
  validation_method = "DNS"

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_route53_record" "validacion_alb" {
  for_each = {
    for opcion in aws_acm_certificate.alb.domain_validation_options : opcion.domain_name => {
      nombre = opcion.resource_record_name
      tipo   = opcion.resource_record_type
      valor  = opcion.resource_record_value
    }
  }

  zone_id         = data.aws_route53_zone.principal.zone_id
  name            = each.value.nombre
  type            = each.value.tipo
  ttl             = 60
  records         = [each.value.valor]
  allow_overwrite = true
}

resource "aws_acm_certificate_validation" "alb" {
  certificate_arn         = aws_acm_certificate.alb.arn
  validation_record_fqdns = [for registro in aws_route53_record.validacion_alb : registro.fqdn]
}