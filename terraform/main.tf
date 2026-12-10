module "network" {
  source = "./modules/network"

  proyecto                      = var.proyecto
  entorno                       = var.entorno
  region                        = var.region
  vpc_cidr                      = var.vpc_cidr
  zonas                         = var.zonas
  habilitar_endpoints_monitoreo = var.habilitar_agente_cloudwatch
}

module "security" {
  source = "./modules/security"

  proyecto = var.proyecto
  entorno  = var.entorno
  vpc_id   = module.network.vpc_id
  region   = var.region
  vpc_cidr = module.network.vpc_cidr
}

module "data" {
  source = "./modules/data"

  proyecto         = var.proyecto
  entorno          = var.entorno
  zonas            = var.zonas
  subredes_datos   = module.network.subredes_datos_ids
  sg_cache_id      = module.security.sg_cache_id
  sg_db_id         = module.security.sg_db_id
  habilitar_aurora = var.habilitar_aurora
  habilitar_cache  = var.habilitar_cache
}

module "auth" {
  source = "./modules/auth"

  proyecto = var.proyecto
  entorno  = var.entorno
}

module "compute" {
  source = "./modules/compute"

  proyecto                    = var.proyecto
  entorno                     = var.entorno
  region                      = var.region
  subredes_publicas           = module.network.subredes_publicas_ids
  subredes_aplicacion         = module.network.subredes_aplicacion_ids
  vpc_id                      = module.network.vpc_id
  sg_alb_id                   = module.security.sg_alb_id
  sg_app_id                   = module.security.sg_app_id
  tabla_notas_nombre          = module.data.tabla_notas_nombre
  tabla_notas_arn             = module.data.tabla_notas_arn
  instance_type               = var.instance_type
  asg_min                     = var.asg_min
  asg_max                     = var.asg_max
  asg_deseado                 = var.asg_deseado
  habilitar_agente_cloudwatch = var.habilitar_agente_cloudwatch
  user_pool_id                = module.auth.user_pool_id
  user_pool_client_id         = module.auth.user_pool_client_id
  jwks_contenido              = data.http.jwks.response_body
  cache_primario              = module.data.cache_endpoint_primario
  cache_lector                = module.data.cache_endpoint_lector
  certificado_alb_arn         = module.certificados.certificado_alb_arn
}

module "messaging" {
  source = "./modules/messaging"

  proyecto       = var.proyecto
  entorno        = var.entorno
  correo_demo    = var.correo_demo
  correo_alertas = var.correo_demo
}

module "api" {
  source = "./modules/api"

  proyecto            = var.proyecto
  entorno             = var.entorno
  subredes_aplicacion = module.network.subredes_aplicacion_ids
  sg_lambda_id        = module.security.sg_lambda_id
  user_pool_arn       = module.auth.user_pool_arn
  sns_topic_arn       = module.messaging.sns_topic_arn
  secreto_arn         = module.data.secreto_arn
}

module "backup" {
  source = "./modules/backup"

  proyecto        = var.proyecto
  entorno         = var.entorno
  recursos_arn    = compact([module.data.tabla_notas_arn, module.data.aurora_arn])
  acciones_alarma = [module.messaging.sns_alertas_arn]
}

module "observability" {
  source = "./modules/observability"

  proyecto                  = var.proyecto
  entorno                   = var.entorno
  region                    = var.region
  sns_alertas_arn           = module.messaging.sns_alertas_arn
  alb_arn_suffix            = module.compute.alb_arn_suffix
  target_group_arn_suffix   = module.compute.target_group_arn_suffix
  asg_nombre                = module.compute.asg_nombre
  asg_max                   = var.asg_max
  api_nombre                = module.api.api_nombre
  api_stage                 = module.api.stage_nombre
  lambda_api_nombre         = module.api.lambda_nombre
  lambda_notificador_nombre = module.messaging.notificador_nombre
  tabla_notas_nombre        = module.data.tabla_notas_nombre
  dlq_nombre                = module.messaging.dlq_nombre
}

module "edge" {
  source = "./modules/edge"

  providers = {
    aws.virginia = aws.virginia
  }

  proyecto        = var.proyecto
  entorno         = var.entorno
  region          = var.region
  bucket_app      = module.data.bucket_app
  api_url         = module.api.api_url
  nombre_sitio    = local.nombre_sitio
  nombre_origen   = local.nombre_origen
  certificado_arn = module.certificados.certificado_cloudfront_arn
}
