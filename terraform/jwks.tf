# Claves públicas de Cognito: EC2 Sync las usa para validar el JWT al abrir el WebSocket.
# Las instancias no tienen internet, así que Terraform las descarga y las sube al bucket de Ansible.
data "http" "jwks" {
  url = "https://cognito-idp.${var.region}.amazonaws.com/${module.auth.user_pool_id}/.well-known/jwks.json"

  request_headers = {
    Accept = "application/json"
  }

  lifecycle {
    postcondition {
      condition     = self.status_code == 200
      error_message = "No se pudieron descargar las claves públicas de Cognito (JWKS)."
    }
  }
}
