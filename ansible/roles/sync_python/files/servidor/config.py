"""Configuración del servidor: todo viene de variables de entorno que escribe Ansible."""
import os


def _entero(nombre, defecto):
    try:
        return int(os.environ.get(nombre, defecto))
    except ValueError:
        return defecto


class Config:
    def __init__(self, entorno=None):
        env = os.environ if entorno is None else entorno
        self.region = env.get("BH_REGION", "us-east-2")
        self.puerto = int(env.get("BH_PUERTO", "3000"))
        self.entorno = env.get("BH_ENTORNO", "dev")
        self.user_pool_id = env.get("BH_USER_POOL_ID", "")
        self.client_id = env.get("BH_CLIENT_ID", "")
        self.ruta_jwks = env.get("BH_RUTA_JWKS", "/opt/bookhive/ansible/jwks.json")
        self.tabla_notas = env.get("BH_TABLA_NOTAS", "")
        # Vacíos = sin ElastiCache (dev sin caché): el estado vive en la memoria de la instancia
        self.cache_primario = env.get("BH_CACHE_PRIMARIO", "")
        self.cache_lector = env.get("BH_CACHE_LECTOR", "") or self.cache_primario
        try:
            self.max_conexiones = int(env.get("BH_MAX_CONEXIONES", "10000"))
        except ValueError:
            self.max_conexiones = 10000
        self.ttl_estado = 6 * 3600  # el estado de la sala es efímero (RNF: TTL)
