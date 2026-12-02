"""Servidor MCP (/mcp/): protocolo JSON-RPC, autenticación por token y aislamiento entre personas."""

import json
from datetime import timedelta
from unittest.mock import patch

from django.core import signing
from django.core.management import call_command
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone

from biblioteca.models import Anotacion, Libro, Prestamo
from biblioteca.services import ia

from .base import ConUsuario


class MCPTests(ConUsuario):
    def setUp(self):
        super().setUp()
        self.anon = Client()  # los clientes MCP no tienen sesión: solo el token
        self.token = ia.token_para(self.usuario)

    def rpc(self, metodo, params=None, id_=1, token=None, **extra):
        cuerpo = {"jsonrpc": "2.0", "method": metodo}
        if id_ is not None:
            cuerpo["id"] = id_
        if params is not None:
            cuerpo["params"] = params
        cab = {"HTTP_AUTHORIZATION": f"Bearer {self.token if token is None else token}"}
        cab.update(extra)
        return self.anon.post(reverse("mcp"), data=json.dumps(cuerpo), content_type="application/json", **cab)

    def llamar(self, nombre, argumentos=None):
        r = self.rpc("tools/call", {"name": nombre, "arguments": argumentos or {}})
        self.assertEqual(r.status_code, 200)
        return r.json()["result"]

    # -------------------------------------------------------------- protocolo
    def test_initialize_y_notificacion(self):
        r = self.rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                    "clientInfo": {"name": "prueba", "version": "1"}})
        res = r.json()["result"]
        self.assertEqual(res["protocolVersion"], "2025-03-26")
        self.assertIn("tools", res["capabilities"])
        self.assertEqual(res["serverInfo"]["name"], "exlibris")
        # versión desconocida → la más reciente que soporta el servidor
        self.assertEqual(self.rpc("initialize", {"protocolVersion": "1999-01-01"}).json()["result"]["protocolVersion"], "2025-06-18")
        # una notificación no tiene respuesta
        self.assertEqual(self.rpc("notifications/initialized", id_=None).status_code, 202)

    def test_lista_de_herramientas(self):
        herramientas = self.rpc("tools/list").json()["result"]["tools"]
        nombres = {t["name"] for t in herramientas}
        self.assertEqual(nombres, {"buscar_libros", "ver_libro", "libros_compartidos", "buscar_anotaciones",
                                   "resumen_biblioteca", "agregar_libro"})
        for t in herramientas:
            self.assertEqual(t["inputSchema"]["type"], "object")
            self.assertNotIn("funcion", t)

    def test_errores_jsonrpc(self):
        self.assertEqual(self.rpc("recursos/inventado").json()["error"]["code"], -32601)
        self.assertEqual(self.rpc("tools/call", {"name": "borrar_todo"}).json()["error"]["code"], -32602)
        r = self.anon.post(reverse("mcp"), data="{no es json", content_type="application/json",
                           HTTP_AUTHORIZATION=f"Bearer {self.token}")
        self.assertEqual(r.json()["error"]["code"], -32700)
        self.assertEqual(self.anon.get(reverse("mcp")).status_code, 405)

    def test_lote_de_mensajes(self):
        lote = [{"jsonrpc": "2.0", "id": 1, "method": "ping"},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
        r = self.anon.post(reverse("mcp"), data=json.dumps(lote), content_type="application/json",
                           HTTP_AUTHORIZATION=f"Bearer {self.token}")
        self.assertEqual([m["id"] for m in r.json()], [1, 2])

    # -------------------------------------------------------------- seguridad
    def test_sin_token_o_token_falso(self):
        self.assertEqual(self.rpc("tools/list", token="").status_code, 401)
        self.assertEqual(self.rpc("tools/list", token="falso").status_code, 401)
        # también acepta la cabecera propia y el parámetro ?token=
        r = self.anon.post(reverse("mcp") + f"?token={self.token}", data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}),
                           content_type="application/json")
        self.assertEqual(r.status_code, 200)

    def test_origen_de_otro_sitio_rechazado(self):
        self.assertEqual(self.rpc("ping", HTTP_ORIGIN="https://sitio-malicioso.com").status_code, 403)
        self.assertEqual(self.rpc("ping", HTTP_ORIGIN="http://localhost:8000").status_code, 200)

    def test_token_caduca(self):
        viejo = signing.dumps({"u": self.usuario.pk, "m": 15}, salt=ia.SAL_TOKEN)
        with patch("django.core.signing.time.time", return_value=__import__("time").time() + 16 * 60):
            self.assertEqual(self.rpc("ping", token=viejo).status_code, 401)
        largo = ia.token_para(self.usuario, minutos=8 * 60)
        with patch("django.core.signing.time.time", return_value=__import__("time").time() + 60 * 60):
            self.assertEqual(self.rpc("ping", token=largo).status_code, 200)

    def test_cada_persona_ve_solo_su_biblioteca(self):
        self.libro(titulo="Mío")
        ajeno = Libro.objects.create(propietario=self.otro, titulo="De Beto")
        libros = self.llamar("buscar_libros")["structuredContent"]["libros"]
        self.assertEqual([l["titulo"] for l in libros], ["Mío"])
        res = self.llamar("ver_libro", {"id": ajeno.pk})
        self.assertTrue(res["isError"])

    # -------------------------------------------------------------- herramientas
    def test_herramientas_de_consulta(self):
        libro = self.libro(estado=Libro.Estado.LEYENDO, pagina_actual=300)
        Anotacion.objects.create(libro=libro, pagina=12, texto="El azar y la búsqueda")
        Prestamo.objects.create(libro=libro, persona="Marta", prestado_el=timezone.localdate() - timedelta(days=4))
        self.assertEqual(self.llamar("buscar_libros", {"estado": "leyendo"})["structuredContent"]["total"], 1)
        detalle = self.llamar("ver_libro", {"id": libro.pk})["structuredContent"]
        self.assertEqual(detalle["notas"][0]["pagina"], 12)
        compartidos = self.llamar("libros_compartidos")["structuredContent"]["compartidos"]
        self.assertEqual((compartidos[0]["persona"], compartidos[0]["dias"]), ("Marta", 4))
        notas = self.llamar("buscar_anotaciones", {"q": "azar"})
        self.assertIn("azar", notas["content"][0]["text"])
        self.assertEqual(self.llamar("resumen_biblioteca")["structuredContent"]["total"], 1)
        self.assertTrue(self.llamar("ver_libro", {})["isError"])  # falta el id

    def test_agregar_libro(self):
        with patch("biblioteca.services.catalogo.completar_datos", return_value={"isbn": "9788432221552", "paginas": 600}):
            res = self.llamar("agregar_libro", {"titulo": "Rayuela", "autores": "Julio Cortázar"})
        self.assertFalse(res["isError"])
        self.assertTrue(res["structuredContent"]["creado"])
        self.assertEqual(Libro.objects.get(propietario=self.usuario).isbn, "9788432221552")
        self.assertTrue(self.llamar("agregar_libro", {"titulo": " "})["isError"])


@override_settings(EXLIBRIS_API_URL="http://localhost:8000")
class TokenMCPComandoTests(ConUsuario):
    def test_comando_genera_token_valido(self):
        from io import StringIO
        salida = StringIO()
        call_command("token_mcp", "ana", "--horas", "2", stdout=salida)
        lineas = salida.getvalue().splitlines()
        self.assertEqual(ia.usuario_de_token(lineas[1].strip()), self.usuario.pk)
        self.assertIn("http://localhost:8000/mcp/", salida.getvalue())
