"""Núcleo do ARA 754 — Mock Server.

Carrega e valida uma configuração JSON de rotas mock (método, caminho com
parâmetros ``{nome}``, status, corpo, headers, latência simulada e cenários
sequenciais de respostas/erros), casa requisições com as rotas, registra o
log de chamadas em memória e sabe resetar cenários e log.

A latência é *simulada/registrada* aqui no núcleo (nunca dorme de verdade),
o que mantém a demo determinística e sem depender de relógio. Quem serve
HTTP (server.py) é que dorme a latência configurada ao responder /mock/...
"""
import copy
import json
import re
import threading

METODOS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
DATA_REFERENCIA = "2026-12-16"

CONFIG_DEMO = {
    "nome": "loja fictícia da demo",
    "rotas": [
        {
            "nome": "buscar cliente",
            "metodo": "GET",
            "caminho": "/clientes/{id}",
            "status": 200,
            "latencia_ms": 40,
            "headers": {"X-Mock-Cenario": "cliente-ok"},
            "corpo": {"id": "{id}", "nome": "Cliente {id}", "plano": "fictício"},
        },
        {
            "nome": "listar clientes",
            "metodo": "GET",
            "caminho": "/clientes",
            "status": 200,
            "latencia_ms": 25,
            "corpo": {"clientes": [{"id": "1", "nome": "Ana (fictícia)"},
                                    {"id": "2", "nome": "Beto (fictício)"}]},
        },
        {
            "nome": "criar pedido (cenários)",
            "metodo": "POST",
            "caminho": "/pedidos",
            "latencia_ms": 90,
            "cenarios": [
                {"status": 201, "corpo": {"pedido": "PED-001", "estado": "criado"}},
                {"status": 201, "corpo": {"pedido": "PED-002", "estado": "criado"}},
                {"status": 500, "corpo": {"erro": "estoque indisponível (fictício)"}},
            ],
        },
        {
            "nome": "consultar estoque",
            "metodo": "GET",
            "caminho": "/estoque/{sku}",
            "status": 200,
            "latencia_ms": 15,
            "corpo": {"sku": "{sku}", "quantidade": 7},
        },
        {
            "nome": "relatório lento",
            "metodo": "GET",
            "caminho": "/relatorio/lento",
            "status": 200,
            "latencia_ms": 800,
            "corpo": {"relatorio": "pronto", "observacao": "latência simulada de 800 ms"},
        },
        {
            "nome": "manutenção programada",
            "metodo": "GET",
            "caminho": "/manutencao",
            "status": 503,
            "latencia_ms": 10,
            "headers": {"Retry-After": "120"},
            "corpo": {"erro": "em manutenção (fictício)"},
        },
    ],
    "roteiro": [
        {"metodo": "GET", "caminho": "/clientes/42"},
        {"metodo": "GET", "caminho": "/clientes"},
        {"metodo": "POST", "caminho": "/pedidos"},
        {"metodo": "POST", "caminho": "/pedidos"},
        {"metodo": "POST", "caminho": "/pedidos"},
        {"metodo": "GET", "caminho": "/estoque/ABC-1"},
        {"metodo": "GET", "caminho": "/relatorio/lento"},
        {"metodo": "GET", "caminho": "/manutencao"},
        {"metodo": "GET", "caminho": "/nao-existe"},
        {"metodo": "DELETE", "caminho": "/clientes/42"},
    ],
}


def _validar_resposta(resp, onde):
    if not isinstance(resp, dict):
        raise ValueError(f"{onde}: resposta deve ser um objeto JSON")
    status = resp.get("status", 200)
    if not isinstance(status, int) or isinstance(status, bool) or not 100 <= status <= 599:
        raise ValueError(f"{onde}: status deve ser inteiro entre 100 e 599 (veio {status!r})")
    latencia = resp.get("latencia_ms", 0)
    if not isinstance(latencia, (int, float)) or isinstance(latencia, bool) or not 0 <= latencia <= 60000:
        raise ValueError(f"{onde}: latencia_ms deve ficar entre 0 e 60000 (veio {latencia!r})")
    headers = resp.get("headers", {})
    if not isinstance(headers, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in headers.items()):
        raise ValueError(f"{onde}: headers deve ser objeto de texto para texto")
    return {
        "status": status,
        "latencia_ms": int(latencia),
        "headers": dict(headers),
        "corpo": copy.deepcopy(resp.get("corpo", {})),
    }


def validar_config(config):
    """Valida a configuração e devolve uma cópia normalizada. ValueError se ruim."""
    if not isinstance(config, dict):
        raise ValueError("configuração deve ser um objeto JSON com 'rotas'")
    rotas_brutas = config.get("rotas")
    if not isinstance(rotas_brutas, list) or not rotas_brutas:
        raise ValueError("'rotas' deve ser uma lista com pelo menos uma rota")
    rotas = []
    for i, bruta in enumerate(rotas_brutas):
        onde = f"rota {i + 1}"
        if not isinstance(bruta, dict):
            raise ValueError(f"{onde}: deve ser um objeto JSON")
        metodo = str(bruta.get("metodo", "GET")).upper()
        if metodo not in METODOS:
            raise ValueError(f"{onde}: método inválido {metodo!r} (use {', '.join(METODOS)})")
        caminho = bruta.get("caminho", "")
        if not isinstance(caminho, str) or not caminho.startswith("/"):
            raise ValueError(f"{onde}: caminho deve começar com '/' (veio {caminho!r})")
        if "?" in caminho or " " in caminho:
            raise ValueError(f"{onde}: caminho não pode ter '?' nem espaços: {caminho!r}")
        segmentos = [s for s in caminho.split("/") if s != ""]
        for seg in segmentos:
            if ("{" in seg or "}" in seg) and not re.fullmatch(r"\{[A-Za-z_][A-Za-z0-9_]*\}", seg):
                raise ValueError(f"{onde}: parâmetro malformado {seg!r} (use {{nome}})")
        if "cenarios" in bruta:
            cenarios_brutos = bruta["cenarios"]
            if not isinstance(cenarios_brutos, list) or not cenarios_brutos:
                raise ValueError(f"{onde}: 'cenarios' deve ser lista com pelo menos uma resposta")
            base = {k: bruta[k] for k in ("latencia_ms", "headers") if k in bruta}
            cenarios = [_validar_resposta({**base, **c}, f"{onde}, cenário {j + 1}")
                        for j, c in enumerate(cenarios_brutos)]
        else:
            cenarios = [_validar_resposta(bruta, onde)]
        rotas.append({
            "nome": str(bruta.get("nome") or f"{metodo} {caminho}"),
            "metodo": metodo,
            "caminho": caminho,
            "segmentos": segmentos,
            "cenarios": cenarios,
        })
    roteiro = config.get("roteiro", [])
    if not isinstance(roteiro, list):
        raise ValueError("'roteiro' deve ser uma lista de {metodo, caminho}")
    roteiro_ok = []
    for i, passo in enumerate(roteiro):
        if not isinstance(passo, dict) or not str(passo.get("caminho", "")).startswith("/"):
            raise ValueError(f"roteiro {i + 1}: precisa de caminho começando com '/'")
        metodo = str(passo.get("metodo", "GET")).upper()
        if metodo not in METODOS:
            raise ValueError(f"roteiro {i + 1}: método inválido {metodo!r}")
        roteiro_ok.append({"metodo": metodo, "caminho": passo["caminho"]})
    return {"nome": str(config.get("nome") or "mocks sem nome"),
            "rotas": rotas, "roteiro": roteiro_ok}


def carregar_config(texto_json):
    """Parseia o texto JSON da configuração e valida. ValueError se ruim."""
    try:
        dados = json.loads(texto_json)
    except (ValueError, TypeError) as e:
        raise ValueError(f"JSON inválido: {e}") from e
    return validar_config(dados)


def _casar(segmentos_rota, caminho):
    """Casa caminho concreto com os segmentos da rota; devolve parâmetros ou None."""
    segmentos = [s for s in caminho.split("/") if s != ""]
    if len(segmentos) != len(segmentos_rota):
        return None
    parametros = {}
    for esperado, recebido in zip(segmentos_rota, segmentos):
        if esperado.startswith("{"):
            parametros[esperado[1:-1]] = recebido
        elif esperado != recebido:
            return None
    return parametros


def _renderizar(corpo, parametros):
    """Substitui {param} nos textos do corpo pelos valores casados."""
    if isinstance(corpo, str):
        texto = corpo
        for chave, valor in parametros.items():
            texto = texto.replace("{" + chave + "}", valor)
        return texto
    if isinstance(corpo, dict):
        return {k: _renderizar(v, parametros) for k, v in corpo.items()}
    if isinstance(corpo, list):
        return [_renderizar(v, parametros) for v in corpo]
    return corpo


class MotorMock:
    """Motor de mocks: casa requisições, avança cenários e registra o log."""

    def __init__(self, config):
        # aceita config bruta (dict do JSON) ou já validada
        self.config = config if config.get("rotas") and "segmentos" in config["rotas"][0] \
            else validar_config(config)
        self._trava = threading.Lock()
        self.reset()

    def reset(self):
        """Zera log de chamadas e volta cada cenário sequencial ao início."""
        with self._trava:
            self.log = []
            self._proximo_cenario = [0] * len(self.config["rotas"])
            self._chamadas_por_rota = [0] * len(self.config["rotas"])

    def atender(self, metodo, caminho, query=""):
        """Atende uma requisição mock. Não dorme: a latência vai registrada."""
        metodo = str(metodo).upper()
        caminho_limpo = "/" + caminho.strip("/") if caminho.strip("/") else "/"
        with self._trava:
            metodos_do_caminho = []
            for i, rota in enumerate(self.config["rotas"]):
                parametros = _casar(rota["segmentos"], caminho_limpo)
                if parametros is None:
                    continue
                if rota["metodo"] != metodo:
                    metodos_do_caminho.append(rota["metodo"])
                    continue
                indice = min(self._proximo_cenario[i], len(rota["cenarios"]) - 1)
                self._proximo_cenario[i] += 1
                self._chamadas_por_rota[i] += 1
                resp = rota["cenarios"][indice]
                resultado = {
                    "status": resp["status"],
                    "headers": dict(resp["headers"]),
                    "corpo": _renderizar(copy.deepcopy(resp["corpo"]), parametros),
                    "latencia_ms": resp["latencia_ms"],
                    "rota": rota["nome"],
                    "parametros": parametros,
                    "cenario": indice + 1,
                    "cenarios_total": len(rota["cenarios"]),
                }
                break
            else:
                if metodos_do_caminho:
                    resultado = {
                        "status": 405,
                        "headers": {"Allow": ", ".join(sorted(set(metodos_do_caminho)))},
                        "corpo": {"erro": "método não permitido nesta rota mock",
                                  "metodos_aceitos": sorted(set(metodos_do_caminho))},
                        "latencia_ms": 0, "rota": None, "parametros": {},
                        "cenario": None, "cenarios_total": None,
                    }
                else:
                    resultado = {
                        "status": 404,
                        "headers": {},
                        "corpo": {"erro": "rota mock não encontrada",
                                  "metodo": metodo, "caminho": caminho_limpo},
                        "latencia_ms": 0, "rota": None, "parametros": {},
                        "cenario": None, "cenarios_total": None,
                    }
            self.log.append({
                "seq": len(self.log) + 1,
                "metodo": metodo,
                "caminho": caminho_limpo,
                "query": query,
                "status": resultado["status"],
                "rota": resultado["rota"],
                "latencia_ms": resultado["latencia_ms"],
                "cenario": resultado["cenario"],
            })
            return resultado

    def resumo(self):
        with self._trava:
            por_status = {}
            for entrada in self.log:
                chave = str(entrada["status"])
                por_status[chave] = por_status.get(chave, 0) + 1
            return {
                "nome": self.config["nome"],
                "rotas": [{
                    "nome": rota["nome"],
                    "metodo": rota["metodo"],
                    "caminho": rota["caminho"],
                    "cenarios": len(rota["cenarios"]),
                    "status_cenarios": [c["status"] for c in rota["cenarios"]],
                    "latencia_ms": rota["cenarios"][0]["latencia_ms"],
                    "chamadas": self._chamadas_por_rota[i],
                } for i, rota in enumerate(self.config["rotas"])],
                "total_chamadas": len(self.log),
                "por_status": dict(sorted(por_status.items())),
                "latencia_total_ms": sum(e["latencia_ms"] for e in self.log),
                "log": list(self.log),
            }


def simular(config_bruta, roteiro=None):
    """Roda um roteiro de requisições num motor novo e devolve o relatório.

    Sem roteiro explícito usa o 'roteiro' da config; sem ele, chama cada
    rota uma vez (parâmetros viram 'exemplo').
    """
    config = validar_config(config_bruta) if not (
        config_bruta.get("rotas") and "segmentos" in config_bruta["rotas"][0]) else config_bruta
    if roteiro is None:
        roteiro = config["roteiro"] or [{
            "metodo": rota["metodo"],
            "caminho": "/" + "/".join(
                "exemplo" if s.startswith("{") else s for s in rota["segmentos"]),
        } for rota in config["rotas"]]
    motor = MotorMock(config)
    chamadas = []
    for passo in roteiro:
        metodo = str(passo.get("metodo", "GET")).upper()
        caminho = str(passo.get("caminho", "/"))
        caminho, _, query = caminho.partition("?")
        r = motor.atender(metodo, caminho, query)
        chamadas.append({"metodo": metodo, "caminho": caminho, **r})
    return {"nome": config["nome"], "referencia": DATA_REFERENCIA,
            "chamadas": chamadas, "resumo": motor.resumo()}


def relatorio_demo():
    """Demo determinística: config fixa + roteiro fixo, sem relógio real."""
    return simular(copy.deepcopy(CONFIG_DEMO))


def resumo_texto(rel):
    linhas = [
        f"Mock Server — {rel['nome']} (dados fictícios, referência {rel['referencia']})",
        f"Roteiro: {len(rel['chamadas'])} chamada(s) simulada(s), "
        f"latência total registrada {rel['resumo']['latencia_total_ms']} ms (simulada, sem espera real)",
    ]
    for c in rel["chamadas"]:
        cenario = f" cenário {c['cenario']}/{c['cenarios_total']}" if c["cenarios_total"] and c["cenarios_total"] > 1 else ""
        rota = c["rota"] or "sem rota"
        corpo = json.dumps(c["corpo"], ensure_ascii=False)
        linhas.append(f"  {c['metodo']:<6} {c['caminho']:<22} → {c['status']} "
                      f"({rota}{cenario}, {c['latencia_ms']} ms) {corpo}")
    por_status = ", ".join(f"{s}×{n}" for s, n in rel["resumo"]["por_status"].items())
    linhas.append(f"Resumo por status: {por_status}")
    return "\n".join(linhas) + "\n"


def grafico_svg():
    """SVG determinístico: latência simulada por rota + chamadas da demo."""
    rel = relatorio_demo()
    rotas = rel["resumo"]["rotas"]
    largura, altura = 820, 120 + 56 * len(rotas)
    max_lat = max((r["latencia_ms"] for r in rotas), default=1) or 1
    cores = ["#c0392b", "#e67e22", "#d4a017", "#27ae60", "#2471a3", "#7d3c98"]
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
        f'viewBox="0 0 {largura} {altura}" font-family="sans-serif">',
        f'<rect width="{largura}" height="{altura}" fill="#f7ead2"/>',
        f'<text x="410" y="44" text-anchor="middle" font-size="26" font-weight="bold" '
        f'fill="#5b3a1e">ARA 754 · Mock Server — latência simulada por rota</text>',
        f'<text x="410" y="72" text-anchor="middle" font-size="15" fill="#8a6d4b">'
        f'demo determinística ({DATA_REFERENCIA}) · barra = latência configurada · '
        f'bolinhas = chamadas no roteiro</text>',
    ]
    for i, rota in enumerate(rotas):
        y = 112 + i * 56
        cor = cores[i % len(cores)]
        barra = round(430 * rota["latencia_ms"] / max_lat)
        partes.append(f'<text x="40" y="{y + 5}" font-size="15" fill="#5b3a1e">'
                      f'{rota["metodo"]} {rota["caminho"]}</text>')
        partes.append(f'<rect x="300" y="{y - 13}" width="{max(barra, 3)}" height="20" rx="4" fill="{cor}"/>')
        partes.append(f'<text x="{308 + max(barra, 3)}" y="{y + 3}" font-size="14" fill="#5b3a1e">'
                      f'{rota["latencia_ms"]} ms</text>')
        for j in range(rota["chamadas"]):
            partes.append(f'<circle cx="{640 + j * 26}" cy="{y - 3}" r="9" fill="{cor}" '
                          f'stroke="#fff8ec" stroke-width="2"/>')
        if rota["chamadas"]:
            partes.append(f'<text x="{640 + rota["chamadas"] * 26 + 6}" y="{y + 3}" '
                          f'font-size="14" fill="#5b3a1e">{rota["chamadas"]} chamada(s)</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
