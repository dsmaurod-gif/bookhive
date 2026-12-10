"""Estado efímero de las salas (página actual) y publicación de eventos entre servidores.

Con ElastiCache (prod): las escrituras y el pub/sub van al PRIMARIO; las lecturas, al endpoint
de lectura (réplica). Sin ElastiCache (dev barato): todo queda en la memoria de la instancia, así
que dos instancias no se ven entre sí; es una limitación declarada del entorno dev.
"""
import asyncio
import json
import time


class EstadoMemoria:
    def __init__(self):
        self._estado = {}
        self._receptor = None

    def al_recibir(self, receptor):
        self._receptor = receptor

    async def iniciar(self):
        return None

    async def cerrar(self):
        return None

    async def guardar_estado(self, sala, estado, ttl):
        self._estado[sala] = (estado, time.time() + ttl)

    async def leer_estado(self, sala):
        valor = self._estado.get(sala)
        if not valor or valor[1] < time.time():
            return None
        return valor[0]

    async def publicar(self, sala, evento):
        if self._receptor:
            await self._receptor(sala, evento)


class EstadoRedis:
    CANAL = "bookhive:salas"

    def __init__(self, primario, lector, puerto=6379):
        import redis.asyncio as redis  # se importa aquí: en dev sin caché no hace falta instalarlo

        self._primario = redis.Redis(host=primario, port=puerto, ssl=True, decode_responses=True)
        self._lector = redis.Redis(host=lector, port=puerto, ssl=True, decode_responses=True)
        self._receptor = None
        self._tarea = None

    def al_recibir(self, receptor):
        self._receptor = receptor

    async def iniciar(self):
        self._tarea = asyncio.create_task(self._escuchar())

    async def cerrar(self):
        if self._tarea:
            self._tarea.cancel()
        await self._primario.aclose()
        await self._lector.aclose()

    async def _escuchar(self):
        # Un solo suscriptor por instancia: reparte a las salas locales
        while True:
            try:
                pubsub = self._primario.pubsub()
                await pubsub.subscribe(self.CANAL)
                async for mensaje in pubsub.listen():
                    if mensaje.get("type") == "message" and self._receptor:
                        datos = json.loads(mensaje["data"])
                        await self._receptor(datos["sala"], datos["evento"])
            except asyncio.CancelledError:
                raise
            except Exception:
                await asyncio.sleep(2)  # reintenta si el primario conmuta por falla

    async def guardar_estado(self, sala, estado, ttl):
        await self._primario.set("sala:%s:estado" % sala, json.dumps(estado), ex=ttl)

    async def leer_estado(self, sala):
        valor = await self._lector.get("sala:%s:estado" % sala)
        return json.loads(valor) if valor else None

    async def publicar(self, sala, evento):
        await self._primario.publish(self.CANAL, json.dumps({"sala": sala, "evento": evento}))
