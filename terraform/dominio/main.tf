resource "aws_route53_zone" "principal" {
  name    = var.dominio
  comment = "Zona alojada persistente de BookHive (no se destruye con dev)"

  lifecycle {
    prevent_destroy = true
  }
}