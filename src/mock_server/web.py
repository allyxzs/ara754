"""Página web do ARA 754: teatrinho de fantoches de dedo.

Palco de caixa de papelão com cortina vermelha de feltro: cada rota mock é
um fantoche de dedo/luva com carinha; clicar no fantoche chama a rota de
verdade em /mock/... e a resposta sai no balãozinho de fala. A plateia de
cabecinhas assiste embaixo e o programa do espetáculo (ao lado) registra
o log de chamadas. Sem CDN, sem rede externa: só fetch na própria origem.
"""


def pagina_html():
    return """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 754 — Mock Server · teatrinho de fantoches de dedo</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 26px 16px 40px; color: #4a2f18;
    font-family: Georgia, "Times New Roman", serif;
    background-color: #efe3cb;
    background-image: radial-gradient(#ddc9a3 1.6px, transparent 1.7px);
    background-size: 26px 26px;
  }
  header { text-align: center; margin-bottom: 18px; }
  h1 { margin: 0; font-size: 34px; letter-spacing: .5px; }
  header p { margin: 6px 0 0; font-style: italic; color: #7a5a35; }
  .sala { display: flex; gap: 22px; flex-wrap: wrap; justify-content: center; align-items: flex-start; }

  /* ===== palco: caixa de papelão ===== */
  .caixa {
    width: min(680px, 96vw); padding: 34px 30px 0; position: relative;
    background-color: #c99e67;
    background-image:
      repeating-linear-gradient(90deg, rgba(120,78,35,.16) 0 3px, transparent 3px 9px),
      repeating-linear-gradient(0deg, rgba(255,240,210,.10) 0 2px, transparent 2px 7px);
    border: 3px solid #9a713f; border-radius: 6px 14px 8px 12px;
    box-shadow: 0 14px 28px rgba(74,47,24,.35), inset 0 0 0 6px rgba(255,244,214,.25);
  }
  .letreiro {
    position: absolute; top: -18px; left: 50%; transform: translateX(-50%) rotate(-1.2deg);
    background: #fff6df; border: 2px dashed #b3543f; border-radius: 4px;
    padding: 4px 18px; font-weight: bold; white-space: nowrap;
    box-shadow: 0 3px 6px rgba(74,47,24,.3);
  }
  .boca {
    position: relative; overflow: hidden; border-radius: 90px 90px 4px 4px / 60px 60px 4px 4px;
    background: #2e1c33; border: 4px solid #8a5f30;
    box-shadow: inset 0 18px 34px rgba(0,0,0,.65);
  }
  .bambolina {
    height: 44px; position: relative; z-index: 3;
    background:
      radial-gradient(circle at 22px -6px, transparent 26px, #a11f2d 27px);
    background-size: 44px 44px; background-repeat: repeat-x;
    filter: drop-shadow(0 4px 3px rgba(0,0,0,.45));
  }
  .cortina {
    position: absolute; top: 0; bottom: 0; width: 64px; z-index: 2;
    background: repeating-linear-gradient(90deg, #7e1420 0 9px, #b32436 9px 17px, #8c1826 17px 25px);
    box-shadow: inset -8px 0 14px rgba(0,0,0,.5);
  }
  .cortina.esq { left: 0; border-radius: 0 0 70% 0 / 0 0 46% 0; }
  .cortina.dir { right: 0; transform: scaleX(-1); border-radius: 0 0 70% 0 / 0 0 46% 0; }
  .fundo {
    min-height: 268px; padding: 6px 74px 0; display: flex; flex-wrap: wrap;
    gap: 8px 14px; justify-content: center; align-content: flex-end;
    background:
      radial-gradient(ellipse 70% 46% at 50% 30%, rgba(255,214,140,.34), transparent 70%),
      linear-gradient(#3a2440, #241631 78%);
  }
  .assoalho {
    height: 34px; position: relative; z-index: 1;
    background: repeating-linear-gradient(90deg, #a4713d 0 54px, #8f5f30 54px 58px);
    border-top: 4px solid #7c5027;
  }

  /* ===== fantoche de dedo ===== */
  .fantoche {
    width: 84px; text-align: center; cursor: pointer; background: none; border: 0;
    font-family: inherit; padding: 0; position: relative;
    animation: balanca 2.6s ease-in-out infinite alternate;
  }
  .fantoche:nth-child(2n) { animation-delay: -.9s; }
  .fantoche:nth-child(3n) { animation-delay: -1.7s; }
  @keyframes balanca { from { transform: translateY(4px) rotate(-1.6deg); }
                        to   { transform: translateY(-5px) rotate(1.6deg); } }
  .fantoche:hover .dedo, .fantoche:focus-visible .dedo { outline: 3px dashed #ffd97a; outline-offset: 3px; }
  .dedo {
    width: 58px; height: 96px; margin: 0 auto; position: relative;
    border-radius: 29px 29px 10px 10px; border: 2px solid rgba(0,0,0,.28);
    box-shadow: inset -8px 0 12px rgba(0,0,0,.22), inset 6px 0 10px rgba(255,255,255,.25);
  }
  .dedo::before, .dedo::after { /* bracinhos de feltro */
    content: ""; position: absolute; top: 58px; width: 20px; height: 11px;
    background: inherit; border: 2px solid rgba(0,0,0,.28); border-radius: 8px;
  }
  .dedo::before { left: -17px; transform: rotate(32deg); }
  .dedo::after { right: -17px; transform: rotate(-32deg); }
  .olho { position: absolute; top: 26px; width: 9px; height: 12px; background: #2b1a12;
          border-radius: 50%; }
  .olho::after { content: ""; position: absolute; top: 2px; left: 2px; width: 3px; height: 3px;
                 background: #fff; border-radius: 50%; }
  .olho.e { left: 15px; } .olho.d { right: 15px; }
  .bochecha { position: absolute; top: 42px; width: 11px; height: 7px; border-radius: 50%;
              background: rgba(255,120,120,.75); }
  .bochecha.e { left: 6px; } .bochecha.d { right: 6px; }
  .boca-f { position: absolute; top: 40px; left: 50%; transform: translateX(-50%);
            width: 20px; height: 11px; border: 3px solid #2b1a12; border-top: 0;
            border-left-color: transparent; border-right-color: transparent;
            border-radius: 0 0 20px 20px; }
  .plaquinha {
    display: inline-block; margin-top: 7px; padding: 2px 7px; max-width: 92px;
    background: #fff6df; border: 1.5px solid #9a713f; border-radius: 3px;
    font-size: 11.5px; line-height: 1.25; color: #5b3a1e; transform: rotate(-1deg);
    box-shadow: 0 2px 3px rgba(0,0,0,.35); word-break: break-word;
  }
  .plaquinha b { color: #a11f2d; }

  /* ===== balão de fala ===== */
  .balao {
    margin: 14px 8px 4px; min-height: 58px; position: relative;
    background: #fffdf4; border: 2.5px solid #5b3a1e; border-radius: 16px;
    padding: 10px 14px; font-size: 14px;
  }
  .balao::before {
    content: ""; position: absolute; top: -13px; left: 64px; width: 20px; height: 20px;
    background: #fffdf4; border-left: 2.5px solid #5b3a1e; border-top: 2.5px solid #5b3a1e;
    transform: rotate(45deg);
  }
  .balao code { font-family: ui-monospace, Menlo, monospace; font-size: 12.5px;
                white-space: pre-wrap; word-break: break-word; }
  .balao .status { font-weight: bold; }
  .ok { color: #1e7a3c; } .erro { color: #b32436; }

  /* ===== plateia ===== */
  .plateia { display: flex; justify-content: center; gap: 6px; margin: -6px 0 0; padding: 0 8px 10px; }
  .cabeca { width: 44px; height: 34px; background: #43302a; border-radius: 50% 50% 6px 6px;
            box-shadow: inset 0 7px 0 rgba(255,255,255,.14); }
  .cabeca:nth-child(2n) { background: #5a4034; transform: translateY(4px); }
  .cabeca:nth-child(3n) { background: #33241f; transform: translateY(2px); }

  /* ===== programa do espetáculo ===== */
  .programa {
    width: min(360px, 96vw); background: #fff8e7; border: 2px solid #b3543f;
    border-radius: 4px; padding: 16px 18px 18px; transform: rotate(.6deg);
    box-shadow: 0 10px 22px rgba(74,47,24,.28);
  }
  .programa h2 { margin: 0 0 2px; font-size: 20px; text-align: center; }
  .programa .sub { text-align: center; font-style: italic; color: #8a6d4b; margin: 0 0 12px; font-size: 13px; }
  .programa h3 { margin: 14px 0 6px; font-size: 15px; border-bottom: 1.5px dashed #c9a86a; padding-bottom: 3px; }
  #log { margin: 0; padding-left: 20px; font-size: 13px; line-height: 1.55;
         font-family: ui-monospace, Menlo, monospace; }
  #log:empty::after { content: "nenhuma chamada ainda — clique num fantoche"; font-family: Georgia, serif;
                      font-style: italic; color: #8a6d4b; margin-left: -20px; }
  textarea {
    width: 100%; min-height: 118px; resize: vertical; padding: 8px 10px;
    font-family: ui-monospace, Menlo, monospace; font-size: 12px; color: #4a2f18;
    background-color: #fffdf4; border: 1.5px solid #c9a86a; border-radius: 3px;
    background-image: repeating-linear-gradient(transparent 0 21px, #e8d9b8 21px 22px);
    line-height: 22px;
  }
  .botoes { display: flex; gap: 8px; margin-top: 10px; flex-wrap: wrap; }
  .botoes button {
    font-family: inherit; font-size: 14px; cursor: pointer; padding: 7px 14px;
    background: #a11f2d; color: #fff6df; border: 2px solid #7e1420; border-radius: 20px;
    box-shadow: 0 3px 0 #7e1420;
  }
  .botoes button:active { transform: translateY(2px); box-shadow: 0 1px 0 #7e1420; }
  .botoes button.secundario { background: #fff6df; color: #7e1420; }
  #resultado { font-size: 12.5px; font-family: ui-monospace, Menlo, monospace;
               white-space: pre-wrap; word-break: break-word; margin: 10px 0 0; }
  footer { text-align: center; margin-top: 22px; color: #8a6d4b; font-style: italic; font-size: 13.5px; }
</style>
</head>
<body>
<header>
  <h1>🎭 ARA 754 — Mock Server</h1>
  <p>APIs falsas fiéis no teatrinho de fantoches de dedo — cada rota é um fantoche, clique para ele falar.</p>
</header>

<div class="sala">
  <section class="caixa" aria-label="Palco de caixa de papelão">
    <div class="letreiro">✂ teatrinho de fantoches de dedo ✂</div>
    <div class="boca">
      <div class="bambolina"></div>
      <div class="cortina esq"></div>
      <div class="cortina dir"></div>
      <div class="fundo" id="palco"></div>
      <div class="assoalho"></div>
    </div>
    <div class="balao" id="balao">A cortina abriu! Clique num fantoche para chamar a rota mock dele em <code>/mock/…</code></div>
    <div class="plateia" aria-hidden="true">
      <div class="cabeca"></div><div class="cabeca"></div><div class="cabeca"></div>
      <div class="cabeca"></div><div class="cabeca"></div><div class="cabeca"></div>
      <div class="cabeca"></div><div class="cabeca"></div><div class="cabeca"></div>
    </div>
  </section>

  <aside class="programa">
    <h2>Programa do espetáculo</h2>
    <p class="sub" id="nome-config">carregando o elenco…</p>
    <h3>Registro de chamadas (log)</h3>
    <ol id="log"></ol>
    <div class="botoes">
      <button class="secundario" id="reset">↺ recomeçar a peça (reset)</button>
    </div>
    <h3>Ensaiar outra peça (config JSON)</h3>
    <textarea id="config" spellcheck="false" aria-label="Configuração JSON de rotas mock">{
  "nome": "minha peça",
  "rotas": [
    {"metodo": "GET", "caminho": "/ola/{nome}",
     "status": 200, "latencia_ms": 30,
     "corpo": {"ola": "{nome}"}}
  ],
  "roteiro": [{"metodo": "GET", "caminho": "/ola/mundo"}]
}</textarea>
    <div class="botoes">
      <button id="simular">▶ simular roteiro</button>
    </div>
    <pre id="resultado"></pre>
  </aside>
</div>

<footer>só em 127.0.0.1:7540 · nenhum fantoche sai da máquina · latência configurada é dormida de verdade em /mock/…</footer>

<script>
const CORES = ["#c0392b","#e67e22","#d4a017","#27ae60","#2471a3","#8e5aa8","#c2185b","#00838f"];
const palco = document.getElementById("palco");
const balao = document.getElementById("balao");
const logEl = document.getElementById("log");

function caminhoExemplo(rota) {
  return rota.caminho.replace(/\\{(\\w+)\\}/g, (m, nome) =>
    nome === "id" ? "42" : nome === "sku" ? "ABC-1" : "exemplo");
}

async function atualizarLog() {
  const r = await fetch("/api/rotas");
  const dados = await r.json();
  document.getElementById("nome-config").textContent =
    "elenco: " + dados.nome + " · " + dados.total_chamadas + " chamada(s) até aqui";
  logEl.innerHTML = "";
  for (const e of dados.log) {
    const li = document.createElement("li");
    li.textContent = e.metodo + " " + e.caminho + " → " + e.status +
      " (" + e.latencia_ms + " ms" + (e.cenario ? ", cenário " + e.cenario : "") + ")";
    logEl.appendChild(li);
  }
  return dados;
}

async function montarElenco() {
  const dados = await atualizarLog();
  palco.innerHTML = "";
  dados.rotas.forEach((rota, i) => {
    const b = document.createElement("button");
    b.className = "fantoche";
    b.title = "chamar " + rota.metodo + " /mock" + caminhoExemplo(rota);
    b.innerHTML =
      '<div class="dedo" style="background:' + CORES[i % CORES.length] + '">' +
        '<span class="olho e"></span><span class="olho d"></span>' +
        '<span class="bochecha e"></span><span class="bochecha d"></span>' +
        '<span class="boca-f"></span></div>' +
      '<span class="plaquinha"><b>' + rota.metodo + "</b> " + rota.caminho +
      "<br>" + rota.nome + "</span>";
    b.addEventListener("click", () => chamar(rota));
    palco.appendChild(b);
  });
}

async function chamar(rota) {
  const caminho = caminhoExemplo(rota);
  balao.innerHTML = "…o fantoche <b>" + rota.nome + "</b> está entrando em cena (" +
    rota.metodo + " /mock" + caminho + ")…";
  const inicio = performance.now();
  try {
    const r = await fetch("/mock" + caminho, { method: rota.metodo });
    const texto = await r.text();
    const ms = Math.round(performance.now() - inicio);
    balao.innerHTML =
      '<span class="status ' + (r.ok ? "ok" : "erro") + '">' + rota.metodo + " /mock" +
      caminho + " → " + r.status + "</span> em " + ms + " ms" +
      ' <small>(latência do fantoche: ' + (r.headers.get("X-Mock-Latencia-Ms") || "?") + " ms)</small><br><code></code>";
    balao.querySelector("code").textContent = texto;
  } catch (e) {
    balao.innerHTML = '<span class="status erro">o fantoche tropeçou:</span> ' + e;
  }
  atualizarLog();
}

document.getElementById("reset").addEventListener("click", async () => {
  await fetch("/api/reset", { method: "POST" });
  balao.textContent = "Peça recomeçada: log limpo e cenários de volta ao primeiro ato.";
  atualizarLog();
});

document.getElementById("simular").addEventListener("click", async () => {
  const saida = document.getElementById("resultado");
  saida.textContent = "ensaiando…";
  const r = await fetch("/api/simular", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ config_texto: document.getElementById("config").value })
  });
  const dados = await r.json();
  saida.textContent = r.ok
    ? dados.chamadas.map(c => c.metodo + " " + c.caminho + " → " + c.status +
        " (" + c.latencia_ms + " ms) " + JSON.stringify(c.corpo)).join("\\n")
    : "erro: " + (dados.erro || r.status);
});

montarElenco();
</script>
</body>
</html>
"""
