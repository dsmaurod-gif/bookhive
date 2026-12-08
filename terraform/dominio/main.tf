resource "aws_route53_zone" "principal" {
  #checkov:skip=CKV2_AWS_38:RNF-01 disponibilidad 99.5%. Un registro DS mal sincronizado con el registrador deja el dominio sin resolver. Se deja como evolución futura.
  name    = var.dominio
  comment = "Zona alojada persistente de BookHive (no se destruye con dev)"

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_cloudwatch_log_group" "consultas_dns" {
  #checkov:skip=CKV_AWS_158:RNF-29 logs 30 dias; el cifrado con KMS propio se deja como mejora
  #checkov:skip=CKV_AWS_338:RNF-29 retencion de 30 dias, no 1 año
  provider          = aws.virginia
  name              = "/aws/route53/${var.dominio}"
  retention_in_days = 30
}

data "aws_iam_policy_document" "route53_logs" {
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.consultas_dns.arn}:*"]
    principals {
      type        = "Service"
      identifiers = ["route53.amazonaws.com"]
    }
  }
}

resource "aws_cloudwatch_log_resource_policy" "route53" {
  provider        = aws.virginia
  policy_name     = "bookhive-route53-query-logging"
  policy_document = data.aws_iam_policy_document.route53_logs.json
}

resource "aws_route53_query_log" "principal" {
  provider                 = aws.virginia
  cloudwatch_log_group_arn = aws_cloudwatch_log_group.consultas_dns.arn
  zone_id                  = aws_route53_zone.principal.zone_id
  depends_on               = [aws_cloudwatch_log_resource_policy.route53]
}