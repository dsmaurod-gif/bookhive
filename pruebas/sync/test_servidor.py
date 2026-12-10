import asyncio
import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from servidor.auth import ErrorDeToken, ValidadorJWT
from servidor.estado import EstadoMemoria
from servidor.notas import NotasNulas
from servidor.principal import decidir_apertura
from servidor.salas import GestorSalas

REGION, POOL, CLIENTE = "us-east-2", "us-east-2_ABC123", "cliente123"
EMISOR = "https://cognito-idp.%s.amazonaws.com/%s" % (REGION, POOL)


@pytest.fixture(scope="module")
def llaves():
    privada = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = json.loads(RSAAlgorithm.to_jwk(privada.public_key()))
    jwk.update({"kid": "k1", "alg": "RS256", "use": "sig"})
    return privada, {"keys": [jwk]}


def token(privada, **extra):
    datos = {"sub": "usuario-1", "iss": EMISOR, "token_use": "id", "aud": CLIENTE,
             "exp": int(time.time()) + 600}
    datos.update(extra)
    datos = {k: v for k, v in datos.items() if v is not None}
    return jwt.encode(datos, privada, algorithm="RS256", headers={"kid": "k1"})


def validador(llaves):
    return ValidadorJWT(REGION, POOL, CLIENTE, llaves[1])


def test_token_valido(llaves):
    assert validador(llaves).validar(token(llaves[0]))["sub"] == "usuario-1"


def test_token_de_acceso_valido(llaves):
    t = token(llaves[0], token_use="access", aud=None, client_id=CLIENTE)
    assert validador(llaves).validar(t)["sub"] == "usuario-1"


@pytest.mark.parametrize("cambio,texto", [
    ({"exp": int(time.time()) - 10}, "vencido"),
    ({"iss": "https://otro.example.com"}, "inválido"),
    ({"aud": "otra-app"}, "otra aplicación"),
    ({"token_use": "refresh"}, "tipo de token"),
])
def test_tokens_rechazados(llaves, cambio, texto):
    with pytest.raises(ErrorDeToken) as e:
        validador(llaves).validar(token(llaves[0], **cambio))
    assert texto in str(e.value)


def test_firma_de_otra_clave(llaves):
    otra = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(ErrorDeToken):
        validador(llaves).validar(token(otra))


def test_sin_token_o_basura(llaves):
    v = validador(llaves)
    for malo in ("", None, "abc.def.ghi", "no-es-un-jwt"):
        with pytest.raises(ErrorDeToken):
            v.validar(malo)


def test_alg_none_rechazado(llaves):
    sin_firma = jwt.encode({"sub": "x", "iss": EMISOR, "exp": int(time.time()) + 60},
                           key=None, algorithm="none", headers={"kid": "k1"})
    with pytest.raises(ErrorDeToken):
        validador(llaves).validar(sin_firma)


# ---- salas ----------------------------------------------------------------------------
class Falsa:
    def __init__(self):
        self.enviados = []

    async def send(self, texto):
        self.enviados.append(json.loads(texto))


def nuevo_gestor(max_conexiones=10):
    return GestorSalas(EstadoMemoria(), NotasNulas(), max_conexiones, 60)


def correr(corutina):
    return asyncio.run(corutina)


def test_cambio_de_pagina_llega_a_los_demas():
    async def caso():
        g = nuevo_gestor()
        a, b = Falsa(), Falsa()
        await g.entrar("club1", a, "ana")
        await g.entrar("club1", b, "beto")
        await g.procesar("club1", a, "ana", json.dumps({"tipo": "pagina", "pagina": 12}))
        assert {"tipo": "pagina", "usuario": "ana", "pagina": 12} in b.enviados
        # un lector nuevo recibe la página actual al entrar
        c = Falsa()
        await g.entrar("club1", c, "carla")
        assert c.enviados[0]["estado"]["pagina"] == 12
    correr(caso())


def test_las_salas_estan_aisladas():
    async def caso():
        g = nuevo_gestor()
        a, b = Falsa(), Falsa()
        await g.entrar("club1", a, "ana")
        await g.entrar("club2", b, "beto")
        await g.procesar("club1", a, "ana", json.dumps({"tipo": "pagina", "pagina": 3}))
        assert not any(m.get("tipo") == "pagina" for m in b.enviados)
    correr(caso())


def test_mensajes_invalidos_no_rompen_nada():
    async def caso():
        g = nuevo_gestor()
        a = Falsa()
        await g.entrar("club1", a, "ana")
        for malo in ("no es json", json.dumps({"x": 1}), json.dumps({"tipo": "pagina", "pagina": -1}),
                     json.dumps({"tipo": "nota", "texto": "x" * 5000}), json.dumps({"tipo": "raro"})):
            await g.procesar("club1", a, "ana", malo)
        assert sum(1 for m in a.enviados if m.get("tipo") == "error") == 5
    correr(caso())


def test_nota_se_persiste_y_se_reparte():
    guardadas = []

    class Notas:
        async def guardar(self, sala, usuario, tipo, contenido):
            guardadas.append((sala, usuario, tipo, contenido))

    async def caso():
        g = GestorSalas(EstadoMemoria(), Notas(), 10, 60)
        a, b = Falsa(), Falsa()
        await g.entrar("club1", a, "ana")
        await g.entrar("club1", b, "beto")
        await g.procesar("club1", a, "ana", json.dumps({"tipo": "nota", "texto": "Qué final", "pagina": 5}))
        assert guardadas == [("club1", "ana", "nota", "Qué final")]
        assert any(m.get("tipo") == "nota" for m in b.enviados)
    correr(caso())


def test_tope_de_conexiones_y_salida_limpia():
    g = nuevo_gestor(max_conexiones=2)

    async def caso():
        a, b = Falsa(), Falsa()
        await g.entrar("s", a, "u1")
        await g.entrar("s", b, "u2")
        assert g.hay_cupo() is False
        await g.salir("s", a)
        assert g.hay_cupo() is True and g.total == 1
        await g.salir("s", a)  # salir dos veces no descuenta dos veces
        assert g.total == 1
        await g.salir("s", b)
        assert g.total == 0 and "s" not in g.salas
    correr(caso())


def test_una_conexion_caida_no_frena_a_las_demas():
    class Rota:
        async def send(self, texto):
            raise RuntimeError("conexión cortada")

    async def caso():
        g = nuevo_gestor()
        rota, sana = Rota(), Falsa()
        g.salas["s"] = {rota: "x"}
        g.total = 1
        await g.entrar("s", sana, "y")
        await g.procesar("s", sana, "y", json.dumps({"tipo": "pagina", "pagina": 1}))
        assert any(m.get("tipo") == "pagina" for m in sana.enviados)
    correr(caso())



def test_rutas(llaves):
    v = validador(llaves)
    assert decidir_apertura("/health", v)[0] == 200
    assert decidir_apertura("/otra", v)[0] == 404
    assert decidir_apertura("/ws", v)[0] == 400                      # sin sala
    assert decidir_apertura("/ws?sala=../x", v)[0] == 400           # sala con caracteres raros
    assert decidir_apertura("/ws?sala=club1", v)[0] == 401          # sin token
    assert decidir_apertura("/ws?sala=club1&token=mal", v)[0] == 401
    ok = decidir_apertura("/ws?sala=club1&token=" + token(llaves[0]), v)
    assert ok[0] is None and ok[2] == {"sala": "club1", "usuario": "usuario-1"}
