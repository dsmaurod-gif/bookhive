"""Hace visible el paquete "servidor" (vive dentro del rol de Ansible) y, si falta, simula solo el import de websockets."""
import os
import sys
import types

RAIZ_SERVIDOR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "ansible", "roles", "sync_python", "files")
)
sys.path.insert(0, RAIZ_SERVIDOR)

try:
    import websockets  # noqa: F401
except ImportError:  # las pruebas unitarias no usan la red: basta con que el import no falle
    for nombre in ("websockets", "websockets.asyncio", "websockets.asyncio.server"):
        sys.modules[nombre] = types.ModuleType(nombre)
    sys.modules["websockets.asyncio.server"].serve = None
