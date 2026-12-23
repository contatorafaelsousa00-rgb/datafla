# DataFla — contexto para o Claude

Painel de dados do Flamengo em 2026, todas as competições, com minutagem por jogador e xG.
Dono: Rafael. Responda em português, de forma breve e direta (ele pede detalhes quando quer aprender).

## Decisões já tomadas (não reabrir sem motivo)

- **Fonte da temporada atual: Highlightly** (`soccer.highlightly.net`, header `x-rapidapi-key`, plano BASIC grátis,
  100 req/dia). Decidido em 15/10/2026 porque o grátis da API-Football não libera o ano corrente
  ("Free plans do not have access to this season, try from 2022 to 2024") nem `?ids=`. Custo: 2 req/jogo
  (`/matches/{id}` + `/box-score/{id}`); `/lineups` não é baixado (só daria formação). Sem busca em lote.
  ID do Flamengo: 108861. Lista da temporada: `/matches?homeTeamId=` e `?awayTeamId=` (não existe `teamId`).
  API-Football fica para 2022–2024. Nunca misturar fontes numa temporada (pastas `raw/` × `raw-highlightly/`).
- **Painel**: não está preso ao desenho antigo; deve mostrar o melhor que os dados permitem (pedido do Rafael, 15/10/2026).
  Tema escuro (preto) por padrão + claro pelo botão; vermelho como destaque; cores de competição: ver identidade abaixo.
- **Identidade visual: direção B "Analítico"** (escolhida em 15/10/2026): marca "datafla." em minúsculas com ponto vermelho,
  logo de barras crescentes (a última vermelha, também favicon); Space Grotesk (títulos), JetBrains Mono (números),
  Inter (texto); escuro #0E0F11 / cartões #17191C / vermelho #FF3341 (claro: #E01E2D) / cinzas frios #8A9099.
  Logos são desenhos próprios: nunca usar escudo ou marca do Flamengo NA IDENTIDADE do datafla (logo, favicon, capa).
  Como símbolo do time nas listas e placares, o escudo do Flamengo aparece igual ao dos adversários (vem da fonte;
  `comum.js`: `logoFla`, `escudoImg`) — pedido do Rafael em 16/10/2026. Propostas em `site/.propostas/` (fora do deploy).
- **API-Football** (api-sports.io, `v3.football.api-sports.io`, header `x-apisports-key`): hoje só para temporadas
  2022–2024 e fotos do elenco (fonte original, antes da Highlightly; plano grátis, 100 req/dia). Escolhida por cobrir as 6 competições com minutagem por jogador.
  Ponto fraco: xG não é documentado; o código captura `expected_goals` de `/fixtures` quando existir.
- **xG**: se a API-Football não trouxer xG suficiente, plano B é uma segunda API só para xG:
  Sportmonks (Starter, 5 ligas, + add-on xG; ~€48/mês, a confirmar) cobre Brasileirão (liga 648)
  e Libertadores (liga 1122) segundo a documentação; Copa do Brasil não aparece com xG em nenhuma
  API oficial. TheStatsAPI (US$50/mês) é a segunda opção. Nunca misturar xG de fornecedores diferentes.
  Ligar as duas APIs: jogos por data + mandante + visitante; jogadores por uma tabela de correspondência manual.
- **Descartados**: Sofascore/FotMob/ESPN (APIs internas, sem autorização), FBref (perdeu a Opta em jan/2026),
  football-data.org (sem escalações no grátis).
- **Banco de dados: nenhum no ar** (reconfirmado em 15/10/2026). O JSON do site tem 1,3 MB (~75 KB gzip) por temporada;
  SQLite fica só local para análise. Reabrir só se vier consulta livre pelo usuário, login ou várias temporadas pesadas.
- **Hospedagem: Firebase Hosting, site estático** lendo `site/dados/<ano>.json`. Sem banco por enquanto;
  Supabase só se vier multi-temporada, consultas livres ou login.
- **Editor**: VS Code/Cursor com Claude Code (sem pagar a IA do Cursor).
- Relatório de decisão da API (Claude Docs): https://claude.ai/code/artifact/bf22ba93-bc03-469e-9fd1-08558ca87e16

## Estrutura

- `coleta/` — Python, só `requests` (+ `pytest`). CLI: `python -m coleta.coletar {status,jogos,elenco,detalhes,processar,tudo,modelo-sumula,sumulas}`.
  - `api.py` cliente com retry, pausa de 6,5 s entre chamadas (`FLA_PAUSA_SEG`), cache em `data/<ano>/raw/`.
  - `normalizar.py` JSON da API → tabelas planas. `validar.py` regras de coerência + completude.
  - `sumulas.py` comparação com súmulas preenchidas à mão (casamento por número da camisa).
  - `exportar.py` traduz nomes de competição/posição e gera `site/dados/<ano>.json`.
  - `inspecionar.py` (`coletar inspecionar`) decide pelos dados reais: `player`/`assist` na substituição,
    time do evento de gol contra, `passes.accuracy` contagem ou %, cobertura de xG por competição.
  - `alteracoes.py` registra o que muda entre coletas do mesmo jogo (mede quando a API estabiliza).
  - **Multi-temporada**: tudo é separado por ano em `data/<ano>/` e `site/dados/<ano>.json` + `temporadas.json`.
    `config.aplicar_temporada(ano)` troca todos os caminhos; CLI aceita `--temporada`. Padrão = ano atual.
    Elenco (`/players/squads`) só existe para a temporada atual.
  - Configuração pelo arquivo `.env` na raiz (modelo `.env.exemplo`, fora do Git; variável do terminal tem prioridade) ou variável de ambiente: `API_FOOTBALL_KEY`, `FLA_TEAM_ID` (127), `FLA_SEASON` (padrão: ano atual), `FLA_DATA_DIR` (pasta base), `FLA_SITE_DADOS`.
- `site/` — HTML/CSS/JS puro, gráficos SVG próprios (`graficos.js`), sem build. Seletor de temporada (`?t=2025`). Abas: Temporada, Jogos, Jogadores, Números, Elenco, Estilo de jogo, Classificação, Sua opinião (detalhes em docs/HISTORICO.md).
  Cores de competição em famílias da identidade (15/10/2026, pedido do Rafael, troca a paleta azul/laranja anterior):
  nacionais em vermelho (Brasileirão --s1, Copa do Brasil --s3), continentais em dourado (Libertadores --s2, Recopa --s6),
  demais em cinzas (Carioca --s4, Supercopa --s5, amistosos --s7). Distinção depende mais de luminosidade que de matiz.
- `scripts/gerar_demo.py` — temporadas FICTÍCIAS 2025 e 2026 em `data-demo/` e `site/dados-demo/` (fora do Git); abrir com `?demo=1`.
- `.github/workflows/atualizar.yml` — disparado a cada 15 min de fora (cron-job.org → workflow_dispatch, horário exato;
  o agendador do GitHub atrasa) + reservas 00:17/07:17 do GitHub. Cada execução roda `coletar planejar` (sem gastar cota):
  coleta se um jogo acabou (início + 2h10) ou 1x por dia (24 h após a última coleta; recoleta jogos das últimas 48 h); senão termina.
  Coletando: testes, `tudo`, commit dos dados, deploy. Push em site/: só testes + deploy.
- Login/Firestore: só se houver dado privado ou recurso por usuário. Lembrar que arquivos do Hosting são públicos mesmo atrás de uma tela de login.

## Regras que valem (o porquê de cada uma está em docs/HISTORICO.md)

**Exibição**
- Placar ou xG de UM jogo: sempre **mandante × visitante**, com os nomes (`comum.js`: `mandanteVisitante`, `confronto`,
  `textoConfronto`). Somas da temporada: "a favor × contra", rotuladas.
- Aba Números: amistosos fora por padrão; prorrogação conta pelo resultado final; W.O. = 3 × 0 (`data/<ano>/correcoes.json`);
  cobrança de disputa de pênaltis (`Shootout`) nunca é gol; gol contra a favor = placar − gols dos jogadores.
- xG, xA e "por 90" só sobre os jogos que têm xG (o Carioca não tem). Resultados vêm do calendário; detalhes, dos jogos baixados.
- Simulador de palpites: só na memória da página, nunca salvo. Filtros, aba e jogo aberto ficam na URL.
- "Hoje" no site = `hojeBR()` (Brasília), nunca `toISOString()`. Ano nos textos = `D.bruto.meta.temporada`.
- CSS: `[hidden] { display: none !important; }` é global de propósito.

**Fonte (Highlightly)**
- Erra placar (lados trocados), titulares, gols e bloqueios em alguns jogos; as correções estão em `coleta/highlightly.py`.
  Restam apontamentos de validação que são limitação dela (Carioca antigo, acréscimos).
- Não tem: lesões recentes, transmissão, mapa de calor, fotos, vídeos. Lesão e transmissão são cadastro manual no admin
  (Firestore `manual/cadastros`, gravado por transação); fotos vêm da API-Football (`coleta/fotos.py`).
- Suspensões e pendurados são ESTIMADOS (3 amarelos na mesma competição). Previsão pré-jogo: a última gerada antes do apito.
- Nunca trocar dado bom por vazio: ver `encolheu`, `_recusar_vazio` e `_manter_o_que_sumiu`.

**Coleta e publicação**
- O workflow roda a cada 15 min (cron-job.org) e `coletar planejar` decide se coleta. Ordem no `tudo`: lista, detalhes, próximos
  jogos, extras, fotos. Extras guardam cota em dia de jogo (`FLA_HL_RESERVA_JOGO`).
- O site abre na temporada mais recente com jogos; em janeiro a nova entra só com o calendário e é anunciada por um aviso.
- `site/dados/`, `site/jogo/`, CSVs e validação são gerados por `processar --todas`; no Git ficam só respostas brutas, fotos e logos.
- Aba nova exige `aba_<nome>` em `firestore.rules` (contagem de acessos). Módulo novo em `site/` exige `modulepreload` no index.html.
- Site parado: admin → Coleta, ou as issues automáticas "Atualização do datafla falhou" e "A coleta do datafla parou".

**Endereços**
- No ar: https://datafla.web.app (projeto Firebase `datafla`; nesta pasta o Firebase CLI já usa a conta certa via `login:use`).
- O token do cron-job.org (fine-grained) vence em 15/10/2027.

## Como trabalhar neste repositório (16/10/2026)

- Publicação: só depois do Rafael validar no servidor local (ou quando ele pede "push"/"commit e push"). Mudança em
  `firestore.rules` precisa de `firebase deploy --only firestore:rules --project datafla` além do push (o workflow só publica o Hosting).
- O Rafael às vezes roda outra sessão do Claude em paralelo na mesma pasta: antes de commitar, conferir `git status`/`git diff`
  e commitar só os próprios trechos (montar o índice a partir do HEAD se um arquivo tiver mudanças das duas sessões); cuidado
  com nomes de classe CSS repetidos entre sessões (ex.: `.chave` × `.chaveamento`).
- Cota da Highlightly: 100 req/dia, dividida com a coleta automática. Conferir `restantes_hoje` antes de chamar a API à mão.
- Antes do push: `python -m coleta.coletar processar`, `python scripts/teste_painel.py` e `python -m pytest -q` (inclui tests/front).
- As skills em `.claude/skills/` vieram de outro projeto: aqui não há "cérebro", board, `docs/SYNC_STATE.md` nem migrations. Se uma
  delas pedir `git add -A` ou push, valem as regras deste arquivo.
- Decisão ou bug que valha lembrar: a regra entra aqui em uma linha; a história, em docs/HISTORICO.md.
