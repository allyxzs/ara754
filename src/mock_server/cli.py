import json
import sys

from .core import carregar_config, grafico_svg, relatorio_demo, resumo_texto, simular
from .server import PORTA, servir

VERSAO = "1.0.0"
USO = f"""ARA 754 — Mock Server (teatrinho de fantoches de dedo)
APIs falsas fiéis: rotas, cenários, latência e erros em JSON. Nada sai da máquina.

Uso:
  ara754 demo                      roteiro determinístico de exemplo
  ara754 simular [mocks.json]      valida a config e simula o roteiro (sem arquivo: stdin)
  ara754 simular --json mocks.json relatório da simulação em JSON
  ara754 grafico [arquivo]         gera o SVG de latências (ou stdout)
  ara754 serve [mocks.json]        teatrinho + rotas mock em http://127.0.0.1:{PORTA}/mock/...
  ara754 --version | --help
"""


def _ler_config(caminho):
    texto = open(caminho, encoding="utf-8").read() if caminho and caminho != "-" \
        else sys.stdin.read()
    return carregar_config(texto)


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("--help", "-h", "ajuda"):
        print(USO)
        return 0
    comando, resto = args[0], args[1:]
    try:
        if comando in ("--version", "-v"):
            print("ara754", VERSAO)
        elif comando == "demo":
            print(resumo_texto(relatorio_demo()), end="")
        elif comando == "grafico":
            if resto:
                with open(resto[0], "w", encoding="utf-8") as f:
                    f.write(grafico_svg())
            else:
                print(grafico_svg(), end="")
        elif comando == "simular":
            json_out = "--json" in resto
            resto = [a for a in resto if a != "--json"]
            rel = simular(_ler_config(resto[0] if resto else None))
            if json_out:
                print(json.dumps(rel, ensure_ascii=False, indent=2))
            else:
                print(resumo_texto(rel), end="")
        elif comando == "serve":
            servir(_ler_config(resto[0]) if resto else None)
        else:
            print("comando desconhecido:", comando, file=sys.stderr)
            print(USO)
            return 1
    except (ValueError, OSError) as e:
        print("erro:", e, file=sys.stderr)
        return 1
    return 0
