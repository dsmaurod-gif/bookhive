"""Persistencia de notas y resaltados en DynamoDB (escritura directa, sin pasar por Aurora)."""
import asyncio
import time
import uuid


class NotasDynamo:
    def __init__(self, tabla, region):
        import boto3  # se importa aquí para poder probar el resto sin boto3

        self._tabla = tabla
        self._cliente = boto3.client("dynamodb", region_name=region)

    async def guardar(self, sala, usuario, tipo, contenido):
        item = {
            "PK": {"S": "SALA#%s" % sala},
            "SK": {"S": "%s#%013d#%s" % (tipo.upper(), int(time.time() * 1000), uuid.uuid4().hex[:8])},
            "usuario": {"S": usuario},
            "tipo": {"S": tipo},
            "contenido": {"S": contenido},
        }
        await asyncio.get_running_loop().run_in_executor(
            None, lambda: self._cliente.put_item(TableName=self._tabla, Item=item)
        )


class NotasNulas:
    """Sin tabla configurada (pruebas locales): descarta en silencio."""

    async def guardar(self, sala, usuario, tipo, contenido):
        return None
