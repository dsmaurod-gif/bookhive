"""Validación del JWT de Cognito al abrir el WebSocket (RNF-20/21)."""
import json

import jwt
from jwt.algorithms import RSAAlgorithm


class ErrorDeToken(Exception):
    """El token no sirve: el mensaje explica por qué (sin revelar claves ni datos)."""


class ValidadorJWT:
    def __init__(self, region, user_pool_id, client_id, jwks):
        self.emisor = "https://cognito-idp.%s.amazonaws.com/%s" % (region, user_pool_id)
        self.client_id = client_id
        self.claves = {}
        for clave in jwks.get("keys", []):
            self.claves[clave["kid"]] = RSAAlgorithm.from_jwk(json.dumps(clave))

    @classmethod
    def desde_archivo(cls, ruta, region, user_pool_id, client_id):
        with open(ruta, "r", encoding="utf-8") as f:
            return cls(region, user_pool_id, client_id, json.load(f))

    def validar(self, token):
        if not token:
            raise ErrorDeToken("falta el token")
        try:
            cabecera = jwt.get_unverified_header(token)
        except jwt.PyJWTError:
            raise ErrorDeToken("token mal formado")
        clave = self.claves.get(cabecera.get("kid"))
        if clave is None:
            raise ErrorDeToken("clave de firma desconocida")
        try:
            datos = jwt.decode(
                token,
                clave,
                algorithms=["RS256"],
                issuer=self.emisor,
                options={"verify_aud": False, "require": ["exp", "iss", "sub"]},
            )
        except jwt.ExpiredSignatureError:
            raise ErrorDeToken("token vencido")
        except jwt.PyJWTError:
            raise ErrorDeToken("token inválido")
        # Cognito: el token de identidad trae "aud"; el de acceso trae "client_id"
        uso = datos.get("token_use")
        if uso == "id":
            cliente = datos.get("aud")
        elif uso == "access":
            cliente = datos.get("client_id")
        else:
            raise ErrorDeToken("tipo de token no permitido")
        if cliente != self.client_id:
            raise ErrorDeToken("el token es de otra aplicación")
        return datos
