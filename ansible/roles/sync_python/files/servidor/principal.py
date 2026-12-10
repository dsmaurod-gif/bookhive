"""Servidor EC2 Sync de BookHive: /health para el ALB y /ws para las salas (WebSocket + JWT)."""
import asyncio
import json
import logging
import signal
from http import HTTPStatus
from urllib.parse import parse_qs, urlsplit

from websockets.asyncio.server import serve

from .auth import ErrorDeToken, ValidadorJWT
from .config import Config
from .estado import EstadoMemoria, EstadoRedis
from .notas import NotasDynamo, NotasNulas
from .salas import SALA_VALIDA, GestorSalas

log = logging.getLogger("bookhive.sync")


def decidir_apertura(ruta, validador):
    """Decide qué hacer con una petición ANTES de abrir el WebSocket.

    Devuelve (estado_http, texto, datos). estado_http None = dejar pasar al WebSocket.
    """
    partes = urlsplit(ruta)
    if partes.path == "/health":
        return 200, "ok\n", None
    if partes.path != "/ws":
        return 404, "no encontrado\n", None
    consulta = parse_qs(partes.query)
    sala = (consulta.get("sala") or [""])[0]
    if not SALA_VALIDA.match(sala):
        return 400, "sala inválida\n", None
    token = (consulta.get("token") or [""])[0]
    try:
        datos = validador.validar(token)
    except ErrorDeToken as error:
        return 401, "no autorizado: %s\n" % error, None
    return None, "", {"sala": sala, "usuario": datos["sub"]}


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cfg = Config()
    validador = ValidadorJWT.desde_archivo(cfg.ruta_jwks, cfg.region, cfg.user_pool_id, cfg.client_id)
    estado = EstadoRedis(cfg.cache_primario, cfg.cache_lector) if cfg.cache_primario else EstadoMemoria()
    notas = NotasDynamo(cfg.tabla_notas, cfg.region) if cfg.tabla_notas else NotasNulas()
    gestor = GestorSalas(estado, notas, cfg.max_conexiones, cfg.ttl_estado)
    await estado.iniciar()

    async def revisar(conexion, peticion):
        codigo, texto, datos = decidir_apertura(peticion.path, validador)
        if codigo is None:
            return None  # sigue al WebSocket
        return conexion.respond(HTTPStatus(codigo), texto)

    async def atender(conexion):
        # La petición ya pasó por revisar(): aquí solo se vuelve a leer la sala y el usuario
        _, _, datos = decidir_apertura(conexion.request.path, validador)
        sala, usuario = datos["sala"], datos["usuario"]
        if not gestor.hay_cupo():  # RNF-15: al llegar al tope, rechazar con un mensaje claro
            await conexion.send(json.dumps({"tipo": "error", "codigo": "capacidad",
                                            "mensaje": "BookHive está al máximo de capacidad. Intenta en unos minutos."}))
            await conexion.close(code=1013, reason="capacidad maxima")
            return
        await gestor.entrar(sala, conexion, usuario)
        try:
            async for texto in conexion:
                await gestor.procesar(sala, conexion, usuario, texto)
        finally:
            await gestor.salir(sala, conexion)

    parar = asyncio.get_running_loop().create_future()
    for senal in (signal.SIGTERM, signal.SIGINT):
        try:
            asyncio.get_running_loop().add_signal_handler(senal, parar.set_result, None)
        except NotImplementedError:
            pass  # Windows no soporta add_signal_handler en ProactorEventLoop

    async with serve(atender, "0.0.0.0", cfg.puerto, process_request=revisar,
                     max_size=64 * 1024, ping_interval=20, ping_timeout=20):
        log.info("EC2 Sync escuchando en el puerto %s (entorno %s)", cfg.puerto, cfg.entorno)
        await parar
    await estado.cerrar()


if __name__ == "__main__":
    asyncio.run(main())
