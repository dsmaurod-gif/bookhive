# BookHive — Infraestructura como Código

Sistema web de lectura sincronizada en tiempo real. Este repositorio contiene el PMV de la infraestructura en AWS, definida con Terraform, configurada con Ansible y desplegada con GitHub Actions.

## Diagrama de arquitectura

![Diagrama de arquitectura de BookHive](docs/BookHive_Diagrama.png)

Región `us-east-2` con dos zonas de disponibilidad (2a y 2b). CloudFront, WAF y su certificado están en `us-east-1`.

## Estructura de carpetas

```text
bookhive/
├── terraform/
│   ├── main.tf, variables.tf, outputs.tf, providers.tf, backend.tf
│   ├── certificados.tf, registros.tf, jwks.tf
│   ├── entornos/prod.tfvars   # Valores de producción
│   ├── dominio/               # Zona Route 53 persistente (pila aparte, no se destruye)
│   └── modules/
│       ├── network/        # VPC, subredes, VPC endpoints y flow logs
│       ├── security/       # Grupos de seguridad
│       ├── data/           # DynamoDB, S3, Secrets Manager, Aurora y ElastiCache (estos dos en prod)
│       ├── auth/           # Cognito
│       ├── compute/        # ALB, Auto Scaling y EC2 Sync
│       ├── messaging/      # SNS, SQS, DLQ, Lambda notificador, SES y tema de alertas
│       ├── api/            # API Gateway y Lambda api_clubes
│       ├── backup/         # AWS Backup (full diario 09:00 UTC, 30 días)
│       ├── observability/  # Alarmas y panel de CloudWatch
│       ├── edge/           # CloudFront y WAF
│       └── certificados/   # Certificados ACM y su validación por DNS
├── ansible/             # Configuración de los EC2 Sync (roles y colecciones de Galaxy)
├── policy/              # Políticas OPA que se evalúan sobre el plan de Terraform
├── pruebas/sync/        # Pruebas del servidor de sincronización
├── docs/                # Diagrama de arquitectura y costos
└── .github/workflows/   # Checkov, despliegue y destrucción de dev y prod
```

## Entornos

| | Dev | Prod |
|---|---|---|
| Rama que lo despliega | `development` | `main` |
| Variables | valores por defecto de `variables.tf` | `terraform/entornos/prod.tfvars` |
| Aurora (writer y reader) y ElastiCache (primario y réplica) | No, para ahorrar costo | Sí, en zonas distintas |
| Auto Scaling de EC2 Sync | mínimo 2, máximo 10, deseado 2 | igual (mínimo 2, máximo 10, deseado 2) |
| Agente de CloudWatch | Sí | Sí |
| Sitio | `https://dev.bookhivegrupo7.xyz` | `https://prod.bookhivegrupo7.xyz` |
| Estado de Terraform | `lab09/dev/terraform.tfstate` | `lab09/prod/terraform.tfstate` |

Dev y prod no se despliegan a la vez: comparten algunos nombres fijos, así que dev se destruye antes de desplegar prod.

## Cómo se despliega

1. Todo cambio entra por **pull request**. `development` y `main` están protegidas: Checkov es obligatorio y no hay push directo.
2. Al hacer merge en `development` (dev) o `main` (prod), GitHub Actions se autentica en AWS con **OIDC**, sin claves guardadas.
3. El pipeline ejecuta `terraform plan`, evalúa las **políticas OPA** del plan (etiquetas obligatorias, ningún ingreso abierto a `0.0.0.0/0` y un tope de 10 instancias en el Auto Scaling) y espera la **aprobación manual** del entorno.
4. Tras la aprobación se aplica el plan. Las EC2 Sync se actualizan por tandas (*instance refresh*, al menos el 50 % sanas).
5. Para apagar un entorno: Actions → **Destruir BookHive (dev)** o **(prod)**.

Los cambios que solo tocan `README.md`, `docs/` o `guias/` no despliegan.

## Servidor de sincronización (EC2 Sync)

Servidor WebSocket en Python (`ansible/roles/sync_python/files/servidor/`), detrás del ALB en la ruta `/ws`:

- Valida el **JWT de Cognito** al abrir la conexión con las claves públicas (JWKS). Sin token válido responde **401**.
- Sincroniza la página, las notas y los resaltados de cada sala. En prod guarda el estado y usa pub/sub en **ElastiCache (Redis)**; en dev, en memoria.
- Guarda las notas y los resaltados en **DynamoDB**.
- Al llegar a su tope de conexiones rechaza las nuevas con un mensaje claro.

## Configuración con Ansible

Las EC2 están en subredes privadas **sin internet**: al arrancar solo descargan del bucket S3 (por el VPC endpoint) lo que preparó el pipeline. Antes de aplicar, el pipeline:

- Descarga las librerías del servidor (`requirements.txt`) como **ruedas para Python 3.9**, igual que las instancias, y comprueba que se instalan sin internet.
- Descarga la colección `ansible.posix` (versión 1.5.4) de Ansible Galaxy.
- Terraform descarga las claves **JWKS** de Cognito.
- Todo eso se sube al bucket S3 junto con los playbooks.

Roles: `sync_python` (servidor y su servicio), `red_websocket` (keepalive de TCP) y `agente_cloudwatch` (métricas de memoria y disco).

## Seguridad

- **Borde:** dominio `bookhivegrupo7.xyz` en Route 53, CloudFront con certificado ACM y **TLS 1.2 como mínimo**, y WAF con reglas administradas de AWS y límite por IP.
- **ALB:** HTTPS 443 con certificado ACM regional; solo acepta tráfico de CloudFront.
- **API:** API Gateway con autorizador de Cognito y throttling.
- **Red:** servidores, bases de datos y caché en subredes privadas, sin puerta NAT; acceso a AWS por VPC endpoints.
- **Secretos:** credenciales de Aurora en Secrets Manager.
- **Pipeline:** Checkov y OPA en cada cambio.

## Observabilidad

- **Panel** `bookhive-<entorno>-panel` en CloudWatch con widgets del ALB (instancias sanas, peticiones, errores 5xx y tiempo de respuesta), CPU del Auto Scaling, API Gateway, errores de Lambda y la cola de mensajes fallidos (DLQ).
- **Alarmas** que avisan por correo a través del tema SNS `bookhive-<entorno>-alertas`: hosts no saludables, errores 5xx, latencia, errores y throttling de Lambda, throttling de DynamoDB, mensajes en la DLQ, respaldo fallido, CPU > 80 % y Auto Scaling cerca del tope (8 de 10 instancias). RNF-28: alerta en ≤ 5 minutos; RNF-17: alerta de respaldo en ≤ 15 minutos.
- **Logs** con retención de 30 días (RNF-29).
- **Agente de CloudWatch** en las EC2: memoria, disco y log de arranque.

## Respaldo

AWS Backup hace un respaldo completo diario a las 09:00 UTC de Aurora y DynamoDB, con retención de 30 días, en una bóveda cifrada con KMS. Las notas y los resaltados tienen además **PITR** en DynamoDB.

## Limitaciones conocidas del PMV

- **Lambda → Aurora:** Aurora está desplegada en prod, pero la Lambda `api_clubes` todavía no lee ni escribe en ella. Hoy devuelve un club de demostración, comprueba que puede leer el secreto de la base y publica los eventos en SNS.
- **Despliegue gradual de Lambda:** existe el alias `live`, pero el reparto de tráfico entre versiones está como ejemplo comentado y no está activo.
- **Alertas por correo:** cada vez que se crea el entorno, el dueño del correo debe confirmar la suscripción de SNS y la identidad de SES. Si no, las alarmas y los correos no llegan.
- **Tema SNS de alertas** sin cifrado configurado (el de eventos usa la clave administrada de AWS).
- **WAF:** al superar el límite por IP responde 403 (no 429) y bloquea los clientes sin cabecera `User-Agent`.
- **Sin pruebas de carga:** las cifras de capacidad son de diseño.