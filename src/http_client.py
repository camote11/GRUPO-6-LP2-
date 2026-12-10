"""Clase base para consultar APIs que devuelven JSON.

Aquí se escribe UNA sola vez lo que toda consulta necesita: reintentar si falla,
revisar el código HTTP, validar la respuesta y guardar el resultado con sus datos
de consulta (fuente, fecha, parámetros). Cada API concreta hereda de esta clase.
"""
import json
import time
from datetime import datetime
from pathlib import Path

import requests


class ErrorAPI(Exception):
    """Único error del proyecto. El atributo 'tipo' dice qué pasó:
    conexion, http, credenciales, parametros, vacia o estructura."""

    def __init__(self, tipo, mensaje):
        super().__init__(mensaje)
        self.tipo = tipo


class ClienteAPI:
    def __init__(self, url_base, headers=None, intentos=3, espera=1,
                 timeout=10, guardar_en=None, sesion=None):
        self.url_base = url_base.rstrip("/")
        self.headers = headers or {}
        self.intentos = intentos        # cuántas veces se intenta antes de rendirse
        self.espera = espera            # segundos de espera base entre intentos
        self.timeout = timeout          # segundos máximos esperando una respuesta
        self.guardar_en = Path(guardar_en) if guardar_en else None
        self.sesion = sesion or requests.Session()   # se puede cambiar en las pruebas
        self.condiciones = "Ver README"

    def validar(self, datos):
        """Cada API revisa aquí que la respuesta sea la esperada. Se redefine en la clase hija."""
        pass

    def get_json(self, ruta, params=None, nombre_archivo=None):
        """Hace la consulta y devuelve el JSON convertido a diccionario de Python."""
        url = self.url_base + "/" + ruta.lstrip("/")
        respuesta, n_intentos = self._pedir(url, params)
        self._revisar_codigo(respuesta)

        try:
            datos = respuesta.json()
        except ValueError:
            raise ErrorAPI("estructura", "La respuesta no es un JSON válido.")

        self.validar(datos)
        if nombre_archivo:
            self._guardar(nombre_archivo, datos, url, params, n_intentos)
        return datos

    def _pedir(self, url, params):
        """Hace el GET. Si falla la conexión o el servidor está ocupado, espera y reintenta."""
        ultimo_error = None
        for intento in range(1, self.intentos + 1):
            try:
                resp = self.sesion.get(url, params=params, headers=self.headers, timeout=self.timeout)
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
                ultimo_error = ErrorAPI("conexion", f"Falló la conexión (intento {intento}): {e}")
                self._esperar(intento)
                continue
            except requests.exceptions.RequestException as e:
                raise ErrorAPI("conexion", f"Error en la solicitud: {e}")

            # 429 = demasiadas consultas; 500 o más = falla del servidor. Vale la pena reintentar.
            if resp.status_code == 429 or resp.status_code >= 500:
                ultimo_error = ErrorAPI("http", f"HTTP {resp.status_code}: {resp.text[:150]}")
                self._esperar(intento)
                continue
            return resp, intento

        raise ultimo_error   # se acabaron los intentos

    def _revisar_codigo(self, resp):
        codigo = resp.status_code
        if codigo == 200:
            return
        if codigo in (401, 403):
            raise ErrorAPI("credenciales", f"HTTP {codigo}: token incorrecto o sin permiso.")
        if codigo in (400, 404, 422):
            raise ErrorAPI("parametros", f"HTTP {codigo}: la API rechazó la consulta. {resp.text[:150]}")
        raise ErrorAPI("http", f"HTTP {codigo}: {resp.text[:150]}")

    def _esperar(self, intento):
        # espera 1 s, 2 s, 4 s... (se duplica en cada intento)
        if self.espera > 0:
            time.sleep(self.espera * 2 ** (intento - 1))

    def _guardar(self, nombre, datos, url, params, n_intentos):
        """Guarda la respuesta y un archivo _meta.json con la fuente, fecha y parámetros.
        El token va en los headers (no en params), por eso nunca queda guardado."""
        if self.guardar_en is None:
            return
        self.guardar_en.mkdir(parents=True, exist_ok=True)
        meta = {
            "fuente": url,
            "fecha_consulta": datetime.now().isoformat(timespec="seconds"),
            "parametros": params or {},
            "intentos": n_intentos,
            "condiciones_de_uso": self.condiciones,
        }
        with open(self.guardar_en / f"{nombre}.json", "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False)
        with open(self.guardar_en / f"{nombre}_meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
