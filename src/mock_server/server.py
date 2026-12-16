"""Servidor HTTP local do ARA 754 (só 127.0.0.1:7540).

Além da página e da API JSON, serve as próprias rotas mock sob o prefixo
/mock/... — é ali que o seu front/teste aponta. A latência configurada é
dormida de verdade nessas respostas (é o ponto de um mock fiel).
"""
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from .core import CONFIG_DEMO, MotorMock, carregar_config, relatorio_demo, simular, validar_config
from .web import pagina_html

PORTA = 7540
VERSAO = "1.0.0"


class Manipulador(BaseHTTPRequestHandler):
    # -- utilidades -----------------------------------------------------
    def _enviar(self, corpo_bytes, status=200, tipo="application/json; charset=utf-8",
                headers=None):
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo_bytes)))
        for chave, valor in (headers or {}).items():
            if chave.lower() not in ("content-type", "content-length"):
                self.send_header(chave, valor)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo_bytes)

    def _json(self, valor, status=200, headers=None):
        self._enviar(json.dumps(valor, ensure_ascii=False, indent=2).encode(),
                     status, headers=headers)

    def _ler_json(self):
        tamanho = min(int(self.headers.get("Content-Length", 0) or 0), 2_000_000)
        bruto = self.rfile.read(tamanho) if tamanho else b"{}"
        return json.loads(bruto or b"{}")

    # -- rotas mock -----------------------------------------------------
    def _atender_mock(self, caminho_mock, query):
        resultado = self.server.motor.atender(self.command, caminho_mock, query)
        if resultado["latencia_ms"]:
            time.sleep(resultado["latencia_ms"] / 1000)
        headers = dict(resultado["headers"])
        headers["X-Mock-Rota"] = resultado["rota"] or "sem-rota"
        headers["X-Mock-Latencia-Ms"] = str(resultado["latencia_ms"])
        corpo = resultado["corpo"]
        if isinstance(corpo, str):
            tipo = headers.pop("Content-Type", "text/plain; charset=utf-8")
            self._enviar(corpo.encode(), resultado["status"], tipo, headers)
        else:
            self._json(corpo, resultado["status"], headers)

    # -- despacho -------------------------------------------------------
    def _despachar(self):
        partes = urlsplit(self.path)
        caminho = unquote(partes.path)
        if caminho == "/mock" or caminho.startswith("/mock/"):
            self._atender_mock(caminho[len("/mock"):] or "/", partes.query)
        elif self.command == "GET" and caminho == "/":
            self._enviar(pagina_html().encode(), 200, "text/html; charset=utf-8")
        elif self.command == "GET" and caminho == "/api/health":
            self._json({"ok": True, "agente": "ara754", "versao": VERSAO, "porta": PORTA})
        elif self.command == "GET" and caminho == "/api/demo":
            self._json(relatorio_demo())
        elif self.command == "GET" and caminho == "/api/rotas":
            self._json(self.server.motor.resumo())
        elif self.command == "POST" and caminho == "/api/reset":
            self._ler_json() if self.headers.get("Content-Length") else None
            self.server.motor.reset()
            self._json({"ok": True, "mensagem": "log limpo e cenários de volta ao início"})
        elif self.command == "POST" and caminho == "/api/simular":
            try:
                dados = self._ler_json()
                if "config_texto" in dados:
                    config = carregar_config(str(dados["config_texto"]))
                    rel = simular(config, dados.get("roteiro"))
                elif "config" in dados:
                    rel = simular(validar_config(dados["config"]), dados.get("roteiro"))
                else:
                    rel = relatorio_demo()
                self._json(rel)
            except (ValueError, TypeError) as e:
                self._json({"erro": f"configuração inválida: {e}"}, 400)
        else:
            self._json({"erro": "não encontrado",
                        "dica": "rotas mock vivem sob /mock/...; API em /api/..."}, 404)

    do_GET = _despachar
    do_POST = _despachar
    do_PUT = _despachar
    do_PATCH = _despachar
    do_DELETE = _despachar
    do_HEAD = _despachar
    do_OPTIONS = _despachar

    def log_message(self, *args):
        pass


def criar_servidor(porta=PORTA, config=None):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)
    servidor.motor = MotorMock(config if config is not None else CONFIG_DEMO)
    return servidor


def servir(config=None):
    servidor = criar_servidor(PORTA, config)
    nome = servidor.motor.config["nome"]
    print(f"ARA 754 Mock Server em http://127.0.0.1:{PORTA} (só localhost) — elenco: {nome}")
    print(f"Rotas mock em http://127.0.0.1:{PORTA}/mock/...  (Ctrl+C para fechar a cortina)")
    servidor.serve_forever()
