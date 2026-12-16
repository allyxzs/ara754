# Changelog

## 1.0.0 — 2026-12-16

- Motor de mocks local: config JSON validada com rotas (método, caminho com
  parâmetros `{nome}`, status, corpo com substituição de parâmetros, headers,
  latência simulada) e cenários sequenciais de respostas/erros.
- Log de chamadas em memória com contagem por rota/status e reset de
  cenários; 404 para rota desconhecida e 405 com `Allow` para método errado.
- Rotas mock servidas de verdade sob `/mock/...` (latência dormida), API JSON
  (`/api/health`, `/api/demo`, `/api/rotas`, `/api/simular`, `/api/reset`) e
  CLI (`demo`, `simular`, `grafico`, `serve`, `--version`).
- Interface teatrinho de fantoches de dedo em 127.0.0.1:7540: palco de caixa
  de papelão, cortina de feltro, cada rota é um fantoche clicável e o
  programa do espetáculo mostra o log.
