# ARA 754 — Mock Server

![demo](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="logo ARA 754">

**APIs falsas fiéis no teatrinho de fantoches de dedo: cada rota é um fantoche que responde com o status, o corpo, a latência e até o erro que você ensaiou — sem depender do servidor de verdade.**

O ARA 754 é um servidor local de mocks (só biblioteca padrão do Python, zero dependências) para desenvolver e testar front-ends e clientes HTTP enquanto a API real não existe — ou quando você precisa que ela falhe do jeito certo. Você descreve as rotas em JSON: método, caminho com parâmetros (`/clientes/{id}`), status, corpo (com substituição de `{id}` nos textos), headers, latência simulada e **cenários sequenciais** (a 1ª chamada responde 201, a 2ª também, a 3ª vira 500 — e fica no último cenário até o reset). Rota desconhecida responde 404 em JSON; método errado na rota certa responde 405 com `Allow`. Tudo fica registrado num log de chamadas em memória, com contagem por rota e por status. 100% local e privado: só escuta em `127.0.0.1:7540`, sem rede externa, sem telemetria.

![print do teatrinho de fantoches de dedo](assets/print.png)

## Exemplo real (demo)

`./bin/ara754 demo` simula o roteiro fixo de `exemplo/mocks.json` (loja fictícia, referência 2026-12-16). A latência na simulação é registrada, não esperada — a saída é determinística:

```text
Mock Server — loja fictícia da demo (dados fictícios, referência 2026-12-16)
Roteiro: 10 chamada(s) simulada(s), latência total registrada 1160 ms (simulada, sem espera real)
  GET    /clientes/42           → 200 (buscar cliente, 40 ms) {"id": "42", "nome": "Cliente 42", "plano": "fictício"}
  GET    /clientes              → 200 (listar clientes, 25 ms) {"clientes": [{"id": "1", "nome": "Ana (fictícia)"}, {"id": "2", "nome": "Beto (fictício)"}]}
  POST   /pedidos               → 201 (criar pedido (cenários) cenário 1/3, 90 ms) {"pedido": "PED-001", "estado": "criado"}
  POST   /pedidos               → 201 (criar pedido (cenários) cenário 2/3, 90 ms) {"pedido": "PED-002", "estado": "criado"}
  POST   /pedidos               → 500 (criar pedido (cenários) cenário 3/3, 90 ms) {"erro": "estoque indisponível (fictício)"}
  GET    /estoque/ABC-1         → 200 (consultar estoque, 15 ms) {"sku": "ABC-1", "quantidade": 7}
  GET    /relatorio/lento       → 200 (relatório lento, 800 ms) {"relatorio": "pronto", "observacao": "latência simulada de 800 ms"}
  GET    /manutencao            → 503 (manutenção programada, 10 ms) {"erro": "em manutenção (fictício)"}
  GET    /nao-existe            → 404 (sem rota, 0 ms) {"erro": "rota mock não encontrada", "metodo": "GET", "caminho": "/nao-existe"}
  DELETE /clientes/42           → 405 (sem rota, 0 ms) {"erro": "método não permitido nesta rota mock", "metodos_aceitos": ["GET"]}
Resumo por status: 200×4, 201×2, 404×1, 405×1, 500×1, 503×1
```

![gráfico de latências simuladas por rota](assets/grafico.svg)

## A configuração (JSON)

```json
{
  "nome": "minha API falsa",
  "rotas": [
    {"nome": "buscar cliente", "metodo": "GET", "caminho": "/clientes/{id}",
     "status": 200, "latencia_ms": 40,
     "headers": {"X-Mock-Cenario": "cliente-ok"},
     "corpo": {"id": "{id}", "nome": "Cliente {id}"}},
    {"nome": "criar pedido", "metodo": "POST", "caminho": "/pedidos",
     "latencia_ms": 90,
     "cenarios": [
       {"status": 201, "corpo": {"pedido": "PED-001"}},
       {"status": 500, "corpo": {"erro": "estoque indisponível"}}
     ]}
  ],
  "roteiro": [
    {"metodo": "GET", "caminho": "/clientes/42"},
    {"metodo": "POST", "caminho": "/pedidos"}
  ]
}
```

- `corpo` pode ser qualquer JSON ou texto puro; `{parametro}` dentro dos textos é substituído pelo valor casado no caminho.
- `cenarios` avança a cada chamada e **fica no último** até o reset; cada cenário pode ter status, corpo, headers e latência próprios (os da rota valem como padrão).
- `latencia_ms` vai de 0 a 60000. Na simulação ela é só registrada; servindo HTTP, ela é dormida de verdade.
- `roteiro` é opcional: sem ele, `simular` chama cada rota uma vez (parâmetros viram `exemplo`).
- Config inválida (método desconhecido, caminho sem `/`, status fora de 100–599, latência negativa, cenários vazios…) é recusada com mensagem clara antes de qualquer chamada.

## Como rodar (CLI)

Requer Python 3.10+ (só biblioteca padrão).

```bash
./bin/ara754 demo                             # roteiro determinístico de exemplo
./bin/ara754 simular exemplo/mocks.json       # valida a config e simula o roteiro
cat mocks.json | ./bin/ara754 simular         # ou pelo stdin
./bin/ara754 simular --json mocks.json        # relatório em JSON (CI/scripts)
./bin/ara754 grafico assets/grafico.svg       # regenera o gráfico SVG (determinístico)
./bin/ara754 serve exemplo/mocks.json         # teatrinho + rotas mock (sem arquivo: demo)
./bin/ara754 --version
```

## Interface web e rotas mock

`./bin/ara754 serve` abre o **teatrinho de fantoches de dedo** em <http://127.0.0.1:7540>: palco de caixa de papelão com cortina de feltro, cada rota é um fantoche de dedo/luva com carinha e plaquinha — clique nele e a resposta de verdade aparece no balãozinho de fala, enquanto o *programa do espetáculo* ao lado registra o log de chamadas e deixa ensaiar outra configuração JSON. A plateia de cabecinhas assiste embaixo.

As rotas mock são servidas sob o prefixo **`/mock/`** — aponte seu front/teste para lá:

```bash
curl http://127.0.0.1:7540/mock/clientes/42     # 200 {"id":"42",...} após 40 ms
curl -X POST http://127.0.0.1:7540/mock/pedidos # 201, 201, depois 500 (cenários)
curl http://127.0.0.1:7540/mock/manutencao      # 503 com Retry-After
```

Toda resposta mock traz `X-Mock-Rota` e `X-Mock-Latencia-Ms` para depurar sem adivinhar.

API JSON (só localhost):

- `GET /api/health` → `{"ok":true,"agente":"ara754","versao":"1.0.0","porta":7540}`
- `GET /api/demo` → relatório da demo determinística
- `GET /api/rotas` → elenco de rotas + log de chamadas + contagens
- `POST /api/simular` com `{"config": {...}}` ou `{"config_texto": "..."}` (e `roteiro` opcional) → relatório da simulação, sem tocar no elenco servido
- `POST /api/reset` → limpa o log e volta os cenários ao primeiro ato

## Testes

```bash
make test    # python3 -m unittest discover -s tests -v  (14 testes)
make check   # testes + gráfico byte a byte + demo + simular o exemplo
```

Os testes cobrem o núcleo (match de rotas e parâmetros, substituição no corpo, 404/405, cenários sequenciais que ficam no último, log/contagens/reset, validação da config), a demo e o gráfico determinísticos (o `grafico.svg` do repo bate byte a byte com o comando) e o servidor em porta efêmera (health, demo, página, `POST /api/simular`, reset e rotas `/mock/...` de verdade, incluindo a sequência 201→201→500 via HTTP).

## Privacidade

Tudo roda na sua máquina: o servidor escuta só em `127.0.0.1`, não faz nenhuma chamada externa, não tem telemetria nem CDN, e o log de chamadas vive só em memória (some ao fechar o processo). Os dados da demo são fictícios.

## Licença

MIT — Copyright (c) 2026 allyxzs. Veja [LICENSE](LICENSE).
