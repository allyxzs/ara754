import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from mock_server.core import (CONFIG_DEMO, MotorMock, carregar_config,
                              grafico_svg, relatorio_demo, simular,
                              validar_config)
from mock_server.server import criar_servidor

RAIZ = os.path.join(os.path.dirname(__file__), "..")


class TestNucleo(unittest.TestCase):
    def test_match_parametro_e_template(self):
        motor = MotorMock(CONFIG_DEMO)
        r = motor.atender("GET", "/clientes/42")
        self.assertEqual(r["status"], 200)
        self.assertEqual(r["corpo"], {"id": "42", "nome": "Cliente 42", "plano": "fictício"})
        self.assertEqual(r["parametros"], {"id": "42"})
        self.assertEqual(r["latencia_ms"], 40)
        self.assertEqual(r["headers"]["X-Mock-Cenario"], "cliente-ok")

    def test_404_e_405(self):
        motor = MotorMock(CONFIG_DEMO)
        self.assertEqual(motor.atender("GET", "/nada")["status"], 404)
        r = motor.atender("DELETE", "/clientes/42")
        self.assertEqual(r["status"], 405)
        self.assertEqual(r["headers"]["Allow"], "GET")
        # segmento a mais não casa
        self.assertEqual(motor.atender("GET", "/clientes/42/extra")["status"], 404)

    def test_cenarios_sequenciais_e_ultimo_repete(self):
        motor = MotorMock(CONFIG_DEMO)
        status = [motor.atender("POST", "/pedidos")["status"] for _ in range(5)]
        self.assertEqual(status, [201, 201, 500, 500, 500])
        cenarios = [e["cenario"] for e in motor.log]
        self.assertEqual(cenarios, [1, 2, 3, 3, 3])

    def test_log_resumo_e_reset(self):
        motor = MotorMock(CONFIG_DEMO)
        motor.atender("GET", "/clientes", query="pagina=2")
        motor.atender("GET", "/manutencao")
        motor.atender("GET", "/nada")
        resumo = motor.resumo()
        self.assertEqual(resumo["total_chamadas"], 3)
        self.assertEqual(resumo["por_status"], {"200": 1, "404": 1, "503": 1})
        self.assertEqual(resumo["latencia_total_ms"], 25 + 10)
        self.assertEqual(resumo["log"][0]["query"], "pagina=2")
        self.assertEqual(resumo["log"][0]["seq"], 1)
        motor.reset()
        self.assertEqual(motor.resumo()["total_chamadas"], 0)
        # cenário volta ao início depois do reset
        motor.atender("POST", "/pedidos")
        motor.atender("POST", "/pedidos")
        motor.reset()
        self.assertEqual(motor.atender("POST", "/pedidos")["cenario"], 1)

    def test_validacao(self):
        ruins = [
            {},
            {"rotas": []},
            {"rotas": [{"metodo": "VOAR", "caminho": "/x"}]},
            {"rotas": [{"metodo": "GET", "caminho": "sem-barra"}]},
            {"rotas": [{"metodo": "GET", "caminho": "/x", "status": 999}]},
            {"rotas": [{"metodo": "GET", "caminho": "/x", "latencia_ms": -5}]},
            {"rotas": [{"metodo": "GET", "caminho": "/x", "headers": {"A": 1}}]},
            {"rotas": [{"metodo": "GET", "caminho": "/x/{id"}]},
            {"rotas": [{"metodo": "GET", "caminho": "/x", "cenarios": []}]},
            {"rotas": [{"metodo": "GET", "caminho": "/x",
                        "cenarios": [{"status": "ok"}]}]},
        ]
        for config in ruins:
            with self.assertRaises(ValueError, msg=str(config)):
                validar_config(config)
        with self.assertRaises(ValueError):
            carregar_config("{json quebrado")

    def test_corpo_texto_e_latencia_do_cenario(self):
        motor = MotorMock({"rotas": [{
            "metodo": "GET", "caminho": "/ola/{nome}", "latencia_ms": 5,
            "cenarios": [{"status": 200, "corpo": "olá, {nome}!"},
                         {"status": 500, "latencia_ms": 7, "corpo": "ops"}]}]})
        r1 = motor.atender("GET", "/ola/mundo")
        self.assertEqual((r1["corpo"], r1["latencia_ms"]), ("olá, mundo!", 5))
        r2 = motor.atender("GET", "/ola/mundo")
        self.assertEqual((r2["status"], r2["latencia_ms"]), (500, 7))

    def test_demo_deterministica_e_totais(self):
        rel = relatorio_demo()
        self.assertEqual(rel, relatorio_demo())
        self.assertEqual(len(rel["chamadas"]), 10)
        self.assertEqual(rel["resumo"]["por_status"],
                         {"200": 4, "201": 2, "404": 1, "405": 1, "500": 1, "503": 1})
        self.assertEqual(rel["resumo"]["latencia_total_ms"], 1160)
        self.assertEqual([c["status"] for c in rel["chamadas"]],
                         [200, 200, 201, 201, 500, 200, 200, 503, 404, 405])

    def test_exemplo_igual_config_demo(self):
        with open(os.path.join(RAIZ, "exemplo", "mocks.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), CONFIG_DEMO)

    def test_simular_sem_roteiro_chama_cada_rota(self):
        rel = simular({"nome": "x", "rotas": [
            {"metodo": "GET", "caminho": "/a/{id}", "corpo": {"id": "{id}"}}]})
        self.assertEqual(rel["chamadas"][0]["caminho"], "/a/exemplo")
        self.assertEqual(rel["chamadas"][0]["corpo"], {"id": "exemplo"})

    def test_grafico_deterministico_e_asset(self):
        self.assertEqual(grafico_svg(), grafico_svg())
        with open(os.path.join(RAIZ, "assets", "grafico.svg"), encoding="utf-8") as f:
            self.assertEqual(f.read(), grafico_svg())


class TestServidor(unittest.TestCase):
    def setUp(self):
        self.srv = criar_servidor(0)  # porta efêmera, nunca a 7540
        self.porta = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.porta}"

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def _get(self, caminho):
        with urllib.request.urlopen(self.base + caminho) as r:
            return r.status, r.headers, r.read().decode()

    def test_health_demo_e_pagina(self):
        _, _, corpo = self._get("/api/health")
        health = json.loads(corpo)
        self.assertEqual((health["ok"], health["agente"], health["porta"]),
                         (True, "ara754", 7540))
        _, _, corpo = self._get("/api/demo")
        self.assertEqual(json.loads(corpo)["resumo"]["latencia_total_ms"], 1160)
        _, _, pagina = self._get("/")
        self.assertIn("Mock Server", pagina)
        self.assertIn("fantoches de dedo", pagina)

    def test_rota_mock_de_verdade(self):
        status, headers, corpo = self._get("/mock/clientes/7")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo)["id"], "7")
        self.assertEqual(headers["X-Mock-Latencia-Ms"], "40")
        self.assertEqual(headers["X-Mock-Rota"], "buscar cliente")
        # 404 do mock também é JSON com o caminho
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._get("/mock/nao-existe")
        self.assertEqual(ctx.exception.code, 404)
        self.assertEqual(json.loads(ctx.exception.read())["caminho"], "/nao-existe")

    def test_cenarios_via_http_e_reset(self):
        def post_pedido():
            req = urllib.request.Request(self.base + "/mock/pedidos", data=b"{}",
                                         headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req) as r:
                    return r.status
            except urllib.error.HTTPError as e:
                return e.code
        self.assertEqual([post_pedido() for _ in range(3)], [201, 201, 500])
        req = urllib.request.Request(self.base + "/api/reset", data=b"{}",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            self.assertTrue(json.load(r)["ok"])
        self.assertEqual(post_pedido(), 201)
        _, _, corpo = self._get("/api/rotas")
        self.assertEqual(json.loads(corpo)["total_chamadas"], 1)

    def test_post_simular_e_erro(self):
        req = urllib.request.Request(
            self.base + "/api/simular",
            data=json.dumps({"config_texto": json.dumps(CONFIG_DEMO)}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as r:
            rel = json.load(r)
        self.assertEqual(len(rel["chamadas"]), 10)
        req = urllib.request.Request(
            self.base + "/api/simular",
            data=json.dumps({"config": {"rotas": []}}).encode(),
            headers={"Content-Type": "application/json"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
