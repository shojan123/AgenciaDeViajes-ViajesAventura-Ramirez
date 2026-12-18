"""Servicios criptograficos oficiales para contrasenas y datos sensibles (PII).

Utiliza exclusivamente la libreria oficial 'cryptography' (PyPI):
- Argon2id con sal aleatoria de 16 bytes para hashing irreversible de contrasenas.
- Fernet (AES-128-CBC + HMAC-SHA256) para cifrado autenticado en reposo de PII.
- HMAC-SHA256 con subclave derivada para indices ciegos (busqueda sin texto plano).
"""

from __future__ import annotations

import hashlib
import hmac
import os

from cryptography.exceptions import InvalidKey
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

from dominio.excepciones import ErrorConfiguracion


class ProtectorDatos:
    """Centraliza el hashing de credenciales y el cifrado de informacion sensible."""

    _ITERACIONES_ARGON2 = 3
    _MEMORIA_KIB = 65_536  # 64 MiB recomendados por OWASP para Argon2id
    _CARRILES = 1
    _LARGO_HASH = 32
    _LARGO_SAL = 16

    def __init__(self, clave_maestra: str) -> None:
        try:
            clave_bytes = clave_maestra.encode("utf-8")
            self._fernet = Fernet(clave_bytes)
        except (TypeError, ValueError) as exc:
            raise ErrorConfiguracion("La clave maestra Fernet no es valida.") from exc

        # Subclave independiente por separacion de dominio para indices ciegos.
        self._clave_indice = hashlib.sha256(
            b"viajes-aventura:indice-ciego:v1:" + clave_bytes
        ).digest()

    def generar_hash_contrasena(self, contrasena: str) -> str:
        """Genera un hash Argon2id en formato PHC con sal criptografica unica."""
        kdf = Argon2id(
            salt=os.urandom(self._LARGO_SAL),
            length=self._LARGO_HASH,
            iterations=self._ITERACIONES_ARGON2,
            lanes=self._CARRILES,
            memory_cost=self._MEMORIA_KIB,
        )
        return kdf.derive_phc_encoded(contrasena.encode("utf-8"))

    def verificar_contrasena(self, contrasena: str, hash_phc: str) -> bool:
        """Verifica una contrasena contra un hash Argon2id almacenado."""
        if not isinstance(contrasena, str) or not isinstance(hash_phc, str):
            return False
        if not (1 <= len(contrasena) <= 128):
            return False
        try:
            Argon2id.verify_phc_encoded(contrasena.encode("utf-8"), hash_phc)
            return True
        except (InvalidKey, ValueError):
            return False

    def cifrar(self, texto_plano: str) -> str:
        """Cifra un dato sensible (correo, RUT, telefono) con integridad autenticada."""
        token = self._fernet.encrypt(texto_plano.encode("utf-8"))
        return token.decode("ascii")

    def descifrar(self, texto_cifrado: str) -> str:
        """Descifra un dato protegido; falla si el token fue alterado o la clave cambio."""
        try:
            datos = self._fernet.decrypt(texto_cifrado.encode("ascii"))
            return datos.decode("utf-8")
        except (InvalidToken, ValueError) as exc:
            raise ErrorConfiguracion(
                "No fue posible descifrar un dato sensible. "
                "Verifique que VIAJES_AVENTURA_KEY coincida con la base de datos."
            ) from exc

    def indice_ciego(self, valor: str) -> str:
        """Genera un indice HMAC-SHA256 deterministico para busquedas sin exponer texto plano."""
        normalizado = valor.strip().lower().encode("utf-8")
        return hmac.new(self._clave_indice, normalizado, hashlib.sha256).hexdigest()
