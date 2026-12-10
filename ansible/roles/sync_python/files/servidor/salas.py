"""Lógica de las salas: no depende de la librería WebSocket, así se puede probar sin red."""
import json
import re

SALA_VALIDA = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
LIMITE_TEXTO = 2000


class GestorSalas:
    def __init__(self, estado, notas, max_conexiones, ttl_estado):
        self.estado = estado
        self.notas = notas
        self.max_conexiones = max_conexiones
        self.ttl = ttl_estado
        self.salas = {}  # sala -> {conexion: usuario}
        self.total = 0
        self.estado.al_recibir(self._entregar_local)

    # ---- entrada y salida de lectores -------------------------------------------------
    def hay_cupo(self):
        return self.total < self.max_conexiones

    async def entrar(self, sala, conexion, usuario):
        self.salas.setdefault(sala, {})[conexion] = usuario
        self.total += 1
        actual = await self.estado.leer_estado(sala)
        await conexion.send(json.dumps({
            "tipo": "bienvenida", "sala": sala, "estado": actual,
            "conectados": len(self.salas[sala]),
        }))
        await self.estado.publicar(sala, {"tipo": "presencia", "usuario": usuario, "accion": "entra"})

    async def salir(self, sala, conexion):
        usuario = self.salas.get(sala, {}).pop(conexion, None)
        if usuario is None:
            return
        self.total -= 1
        if not self.salas[sala]:
            del self.salas[sala]
        await self.estado.publicar(sala, {"tipo": "presencia", "usuario": usuario, "accion": "sale"})

    # ---- mensajes del lector ----------------------------------------------------------
    async def procesar(self, sala, conexion, usuario, texto):
        try:
            msg = json.loads(texto)
            tipo = msg["tipo"]
        except (ValueError, KeyError, TypeError):
            await conexion.send(json.dumps({"tipo": "error", "mensaje": "Mensaje inválido"}))
            return
        if tipo == "ping":
            await conexion.send(json.dumps({"tipo": "pong"}))
        elif tipo == "pagina":
            pagina = msg.get("pagina")
            if not isinstance(pagina, int) or pagina < 0:
                await conexion.send(json.dumps({"tipo": "error", "mensaje": "Página inválida"}))
                return
            evento = {"tipo": "pagina", "usuario": usuario, "pagina": pagina}
            await self.estado.guardar_estado(sala, {"pagina": pagina, "usuario": usuario}, self.ttl)
            await self.estado.publicar(sala, evento)
        elif tipo in ("nota", "resaltado"):
            contenido = msg.get("texto")
            if not isinstance(contenido, str) or not contenido or len(contenido) > LIMITE_TEXTO:
                await conexion.send(json.dumps({"tipo": "error", "mensaje": "Texto inválido"}))
                return
            await self.notas.guardar(sala, usuario, tipo, contenido)  # persistencia directa
            await self.estado.publicar(sala, {"tipo": tipo, "usuario": usuario, "texto": contenido,
                                               "pagina": msg.get("pagina")})
        else:
            await conexion.send(json.dumps({"tipo": "error", "mensaje": "Tipo desconocido"}))

    # ---- reparto a los lectores de ESTA instancia -------------------------------------
    async def _entregar_local(self, sala, evento):
        carga = json.dumps(evento)
        for conexion in list(self.salas.get(sala, {})):
            try:
                await conexion.send(carga)
            except Exception:
                pass  # una conexión caída no debe frenar al resto de la sala
