"""Prueba de humo en tu PC: levanta el servidor de verdad y simula lectores por WebSocket.

Antes:  pip install -r ansible/roles/sync_python/files/requirements.txt   (en un entorno virtual)
Uso:    python pruebas/sync/probar_local.py     (desde la raíz del repositorio)
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm
from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "ansible", "roles", "sync_python", "files"))
PUERTO, REGION, POOL, CLIENTE = 3999, "us-east-2", "us-east-2_PRUEBA", "cliente-prueba"
EMISOR = "https://cognito-idp.%s.amazonaws.com/%s" % (REGION, POOL)


def hacer_token(privada, sub):
    datos = {"sub": sub, "iss": EMISOR, "token_use": "id", "aud": CLIENTE, "exp": int(time.time()) + 600}
    return jwt.encode(datos, privada, algorithm="RS256", headers={"kid": "k1"})


def verificar(condicion, texto):
    print(("OK    " if condicion else "FALLA ") + texto)
    if not condicion:
        sys.exit(1)


async def principal():
    privada = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(RSAAlgorithm.to_jwk(privada.public_key()))
    jwk.update({"kid": "k1", "alg": "RS256", "use": "sig"})
    carpeta = tempfile.mkdtemp()
    ruta_jwks = os.path.join(carpeta, "jwks.json")
    with open(ruta_jwks, "w") as f:
        json.dump({"keys": [jwk]}, f)

    entorno = dict(os.environ, BH_PUERTO=str(PUERTO), BH_REGION=REGION, BH_USER_POOL_ID=POOL,
                   BH_CLIENT_ID=CLIENTE, BH_RUTA_JWKS=ruta_jwks, BH_MAX_CONEXIONES="2")
    proceso = subprocess.Popen([sys.executable, "-m", "servidor"], env=entorno, cwd=RAIZ)
    try:
        for _ in range(30):  # espera a que arranque
            try:
                urllib.request.urlopen("http://127.0.0.1:%d/health" % PUERTO, timeout=1)
                break
            except Exception:
                time.sleep(0.5)
        r = urllib.request.urlopen("http://127.0.0.1:%d/health" % PUERTO, timeout=2)
        verificar(r.status == 200, "/health responde 200 (lo que verifica el ALB)")

        try:
            async with connect("ws://127.0.0.1:%d/ws?sala=club1" % PUERTO):
                verificar(False, "sin token NO debe abrir")
        except InvalidStatus as e:
            verificar(e.response.status_code == 401, "sin token: 401 antes de abrir el WebSocket")

        url = "ws://127.0.0.1:%d/ws?sala=club1&token=" % PUERTO
        async with connect(url + hacer_token(privada, "ana")) as ana, \
                   connect(url + hacer_token(privada, "beto")) as beto:
            bienvenida = json.loads(await ana.recv())
            verificar(bienvenida["tipo"] == "bienvenida", "Ana recibe la bienvenida")
            await ana.send(json.dumps({"tipo": "pagina", "pagina": 7}))
            visto = False
            for _ in range(5):
                mensaje = json.loads(await asyncio.wait_for(beto.recv(), 3))
                if mensaje.get("tipo") == "pagina":
                    visto = mensaje["pagina"] == 7
                    break
            verificar(visto, "Beto ve en vivo que Ana pasó a la página 7")

            try:
                async with connect(url + hacer_token(privada, "carla")) as carla:
                    mensaje = json.loads(await asyncio.wait_for(carla.recv(), 3))
                    verificar(mensaje.get("codigo") == "capacidad", "al tope (2): mensaje claro de capacidad")
            except Exception as e:
                verificar(False, "el tercer lector debía recibir un mensaje de capacidad: %r" % (e,))
        print("\nTodo bien: el servidor valida el JWT, sincroniza la sala y respeta el tope.")
    finally:
        proceso.terminate()


asyncio.run(principal())
