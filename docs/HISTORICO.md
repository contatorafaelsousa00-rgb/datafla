# Histórico do DataFla

Registro do que foi feito, dos bugs e do porquê das decisões (out–dez/2026), tirado do CLAUDE.md em 23/12/2026.
Consulte quando precisar do motivo de uma regra; o que vale hoje está no CLAUDE.md. Entradas novas no fim.

## Disponibilidade dos dados após o jogo

Pesquisa (15/10/2026): a API-Football diz atualizar placar/eventos a cada 15 s ao vivo; o guia oficial
manda buscar estatísticas de jogador após o apito final; não há prazo publicado para correções
(um post antigo fala em atualização a cada 5 min no endpoint de jogadores). Concorrentes: TheStatsAPI
diz estabilizar em 1–2 h. Por isso: recoleta até 48 h e `alteracoes.csv` para medir na prática.

## Estado atual (atualizado em 16/10/2026)

- 2024 coletado pela API-Football (75 jogos) e 2026 pela Highlightly: 41 de 58 jogos encerrados; os 17 restantes
  (mais antigos, incluindo Carioca/Supercopa/Recopa) chegam na próxima coleta, quando a cota diária renovar.
- Respostas da Highlightly ficam versionadas em `data/<ano>/raw-highlightly/` (o workflow faz commit), para a coleta
  não baixar de novo e o site nunca sair parcial. Segredos `HIGHLIGHTLY_KEY` e `FIREBASE_SERVICE_ACCOUNT` cadastrados;
  disparo pelo cron-job.org funcionando desde 15/10/2026 (token fine-grained vence em 15/10/2027).
- `coleta/highlightly.py`: cliente, coleta com parada antes de esgotar a cota (`FLA_HL_RESERVA`), normalização nativa
  (mesmas tabelas da API-Football + xg/xa/xgot por jogador, previsão pré-jogo, clima, tabela `finalizacoes`).
- Validador usa a duração real do jogo (minutos incluem acréscimos). Restam alertas de fonte: 12º titular com 0 min
  em alguns jogos; finalizações dos jogadores ≠ total do time em vários jogos (a investigar).
- Painel redesenhado (15/10/2026), só 2026 (2024 saiu do site a pedido do Rafael; `data/2024/` segue local, fora do Git):
  6 abas — Temporada (KPIs, saldo de xG jogo a jogo, pontos × esperado, tendência, casa × fora, contra a previsão),
  Jogos (relatório: previsão, linha do tempo, comparativo, escalação com xG/nota, mapa do gol), Jogadores (grupos
  Geral/Ataque/Criação/Defesa/Goleiros, totais ou por 90, perfil com percentis vs mesma posição, nota por jogo, dispersões),
  Elenco (em alta/baixa, carga 30 dias, rotação, minutagem), Estilo de jogo (médias × adversários, finalizações e gols por
  momento, gols × xG, posse e último terço), Dados (cobertura, completude, apontamentos). Resultados vêm do calendário
  (todos os encerrados); visões de detalhe usam só jogos já baixados. Símbolos das competições = logos da Highlightly.
  Filtros (15/10/2026): barra fixa abaixo do topo — competição de seleção única (símbolos; nome na selecionada),
  período (temporada, últimos 10/5, mês; aplicado depois de competição e mando), mando, resumo com "Limpar filtros";
  no celular vira botão "Filtros (n)". Ficam na URL: `?comp=brasileirao&periodo=10&mando=casa` (mês: `periodo=2026-09`).
- No ar: https://datafla.web.app (projeto Firebase `datafla` na conta contatorafaelsousa00@gmail.com; nesta pasta o
  Firebase CLI usa essa conta via `firebase login:use`; a conta padrão da máquina é outra, de trabalho).
- Cartão "Próximo jogo" no topo da Temporada: `coletar proximo` (1 req, renovado a cada 6 h, roda depois dos detalhes
  no `tudo`) → `proximo` no JSON; sem detalhe (ex.: filtro de competição), o cartão usa o calendário.
- Fotos dos jogadores (15/10/2026): Highlightly não tem (logo null no box-score e em /players/{id}); vêm do elenco atual
  da API-Football (`coletar fotos`, 1 req, renovado a cada 7 dias, segredo opcional API_FOOTBALL_KEY no workflow),
  casadas por nome/número (`coleta/fotos.py`): 30 de 31 que jogaram em 2026 (Everton, Lorran, Wallace fora do elenco atual).
  Copiadas para `site/fotos/` e servidas pelo próprio site (a rede do Rafael não resolve media.api-sports.io);
  sem cópia local, o JSON leva a URL original. O workflow faz commit de `site/fotos`.
- Jogadores: cada grupo abre ordenado pela estatística principal (gols, assistências, desarmes, gols evitados);
  perfil em seções Ataque/Criação/Defesa, cada uma da melhor para a pior posição no elenco.
- Aba "Dados" saiu (relatório de qualidade segue em data/<ano>/validacao/). Entrou "Sua opinião" (15/10/2026):
  formulário de elogios/críticas/sugestões grava em Firestore (`opinioes`, banco (default) em nam5) via REST com a
  chave pública do app web; `firestore.rules` só permite criar com campos validados; leitura só pelo console:
  https://console.firebase.google.com/project/datafla/firestore/databases/-default-/data/~2Fopinioes
- Testes: `python -m pytest` (coleta) + `python scripts/teste_painel.py` (fumaça) + `tests/front/` (Playwright, ~1,5 min:
  abas nos 2 temas, celular sem rolagem lateral, tela do jogo, tabela Jogadores, pré-jogo, contraste WCAG, seletor de
  competição, lógica do mata-mata com jogos inventados, PNG exportado). Pulam sem Playwright/dados; rodam no workflow antes do deploy.
- **Regra de exibição (16/10/2026)**: todo placar ou xG de UM jogo aparece na ordem **mandante × visitante**, com os nomes
  (`comum.js`: `mandanteVisitante`, `confronto`, `textoConfronto`). Somas da temporada ficam "a favor × contra", rotuladas.
- Jogo clicado (disputado ou próximo) abre numa tela inteira (`#modal-jogo` em tela cheia, conteúdo até 1400 px, botão "Voltar para a lista"), não rola a página;
  links diretos `?aba=jogos&jogo=<id>` e `?aba=jogos&proximo=<id>`.
- Correções da fonte (auditoria de 16/10/2026, `coleta/highlightly.py`): placar com lados trocados (Madureira 22/02 e
  03/03, Lausanne 08/07) → `placar()` usa os lances de gol quando dão exatamente o placar invertido (campanha 31V 14E 14D →
  34V 14E 11D); cobranças da disputa de pênaltis viram tipo `Shootout` (não contam como gol nem entram na linha do tempo);
  mais de 11 titulares (Carioca de janeiro, time alternativo) → `_corrigir_titulares` usa substituições + minutos;
  box-score sem gols/assistências → `_completar_gols_pelos_lances` (ids dos lances). Painel: `preencher()` em comum.js
  evita "null" escrito na tela; lance sem nome mostra "jogador não informado". Restam limitações da fonte nos jogos
  antigos do Carioca (box-score incompleto) e Atlético-MG 26/04 (um gol sem lance).
- Dados complementares (16/10/2026, `coleta/extras.py`, `coletar extras`, roda no `tudo` depois dos próximos jogos):
  `/lineups` (escalação por linha + formação; 1 vez por jogo, até 25 por coleta), `/standings` (tabelas; diária se a
  competição ainda tem jogo), `/players/{id}/statistics` (carreira; semanal, 12 por coleta, por minutos), e
  `/matches?leagueId=61205` (380 jogos do Brasileirão em 4 páginas, a cada 20 h). A API NÃO tem mapa de calor, coordenadas
  nem posição média; vídeos vêm vazios no plano grátis; odds fora do plano. Painel: campinho (`graficos.campinho`,
  mandante à esquerda/em cima), aba **Classificação** (`classificacao.js`: tabela calculada dos jogos = igual à oficial;
  simulador de palpites só na memória da página (desde 11/11/2026: guardado no navegador, a simulação voltava dias depois no
  lugar da tabela real; aviso "Simulação" com "Ver a tabela real"); chances por 4.000 simulações Poisson com força casa/fora encolhida para a
  média, semente fixa), Formações (Estilo de jogo), Carreira (perfil), xGOT enfrentado (goleiros), Ataques (comparativo),
  posição na tabela no próximo jogo. Regras do Firestore ganharam `aba_classificacao` (publicar regras junto com o site).
- Ficha do elenco (16/10/2026): `/players/{id}` (perfil com dados do Transfermarkt: nascimento, altura, pé, nacionalidade,
  posição detalhada, contrato, chegada, valor de mercado com histórico, lesões, rumores) → raw `perfil_<id>`, tabela `perfis`
  (`extras.linhas_perfis`), semanal, 15 por coleta (relacionados nas escalações primeiro). Aba Elenco tem subabas
  Desempenho | Ficha do elenco (`?sub=ficha`), agrupada por posição; só quem tem clube atual Flamengo (base marcada).
- Transmissão (TV/streaming): nenhuma das fontes atuais tem. Pagas com canais por jogo: Sportmonks (TV stations por fixture),
  SoccersAPI (broadcast). Alternativa grátis: cadastro manual pelo admin (não feito; aguardando decisão).
- CSS: regra global `[hidden] { display: none !important; }` — regras com `display: grid` anulavam o atributo hidden
  (causa do bug "clico no Bahia e aparece o Estudiantes": o relatório anterior ficava visível no modal).
- Pré-jogo e comparador (16/10/2026): banner "Próximo jogo" (Temporada) abre a tela do jogo. Tela do próximo jogo
  (`preview.js`): desfalques do Flamengo (suspensos/pendurados ESTIMADOS pela regra de 3 amarelos na competição, sem
  quem já saiu; lesionados do perfil), prováveis escalações no campinho (Flamengo = formação/vagas do último jogo; em cada posição
  detalhada do perfil entra o mais usado NA COMPETIÇÃO do jogo, fora desfalques (substituto de desfalque tracejado); quem volta de suspensão retoma a vaga; adversário = escalação do último jogo dele, `/lineups` do id em `forma_<adv>`, 1 req),
  momento (últimos 5), campanha na competição com o mesmo mando, histórico do árbitro. A fonte NÃO traz lesões recentes (ex.: Arrascaeta
  fora desde 20/09; perfil só tem lesões até jun/2026; /injuries da API-Football é só 2022–2024): seção única "Lesionados ou fora dos últimos jogos" (lesão do perfil + titulares
  frequentes (900+ min) fora dos relacionados (box-score inclui o banco) em 2+ jogos seguidos, motivo não informado.
  Ausências explicadas por suspensão (vermelho ou 3º/6º… amarelo no jogo anterior da MESMA competição) não contam;
  quem as cumpriu aparece em "Voltam de suspensão" (ex.: Jorginho, expulso vs Del Valle e vs Santos).
  Pendurados aparecem no campinho com dois cartões amarelos. Aba Jogos → "Comparar calendário"
  (`calendario.js`): jogos restantes do Brasileirão de 2 times com chance por jogo pelo modelo exato
  (`classificacao.probabilidades`), pontos esperados e projeção; padrão Flamengo × vizinho na tabela.
  Exportar imagem (`imagem.js`, canvas 1080 px ×2, PNG; celular abre o compartilhar): Simplificada (jogos, CASA/FORA,
  posição do rival) e Detalhada (+ data, chances, pontos esperados, projeção, resumo). Sempre com marca e datafla.web.app.
- Relatório do jogo disputado com abas Resumo | Jogadores (`tabela-partida.js`, 16/10/2026): box-score dos dois times
  (só colunas que a fonte trouxe), ordenável, filtro por time, clique abre a ficha. Escanteios/cruzamentos por jogador não existem na fonte.
- Classificação de outras competições (16/10/2026): seletor Brasileirão | Libertadores | Copa do Brasil | Carioca (`?tabela=`).
  Grupos vêm de `/standings` (tabela `classificacao`); mata-mata de `copa_<liga>` = `/matches?leagueId=` das copas (2 páginas,
  a cada 20 h enquanto houver jogo aberto) → tabela `mata_mata` (só fases eliminatórias, com pênaltis). `copas.js`:
  confrontos ida+volta somados, ordem do chaveamento de trás para frente, coluna da Final "a definir" até a fonte criar o jogo.
- Tabela do Brasileirão parada sem a rodada (bug de 18/10/2026, Bahia × Flamengo; corrigido em 19/10/2026): as renovações de
  pré-jogo gastavam a cota em extras e `liga_61205` (último da fila, a cada 20 h) ficou de 17/10 18:30. Agora: `liga_*` com jogo
  terminado depois do download (`extras.jogos_sem_resultado`) vai para o início dos extras (3 h+ entre renovações) e o `planejar`
  dispara a coleta por isso; em dia de jogo do Flamengo os extras não essenciais deixam `FLA_HL_RESERVA_JOGO` (25) de folga;
  o resultado do Flamengo entra na liga pela lista dele (mesmo id); `meta.liga` = {coletado_em, sem_resultado} e o aviso
  `avisoLiga()` aparece na Classificação e no Comparar calendário.
- Deploy parado de 22 a 27/10/2026 (site ficou em Bahia × Flamengo; a coleta seguia normal): o passo "Publicar no Firebase"
  falhava porque a 15.34.1 do firebase-tools (21/10) passou a checar se a API do Hosting está ativa e a conta de serviço do
  deploy não tinha permissão. Solução definitiva (28/10): papel "Service Usage Consumer" para a conta de serviço no IAM; a
  action voltou a usar o firebase-tools mais novo (ficou `ubuntu-24.04` e Node 22 por previsibilidade). Push no próprio workflow agora dispara deploy. Se o site parar de
  atualizar: ver se as execuções "coletou" falham no último passo (admin → Coleta mostra falhas).
- Virada de temporada e aviso de falha (28/10/2026): o deploy roda `processar --todas` (todas as temporadas com dados em
  `data/<ano>/raw-highlightly/`; antes só o ano do relógio, e em 1º/jan a temporada anterior sumiria do site) e o site abre na
  temporada mais recente com jogos (`temporadas.json` → `jogos > 0`). Falha no workflow abre a issue "Atualização do datafla
  falhou" (label `falha-automatica`; uma só enquanto aberta) e ela fecha sozinha na próxima publicação que der certo.
- Melhorias da análise de 28/10/2026:
  - Carga: `adversarios` e `carreira` vão para `<ano>-extra.json` (exportar.EXTRAS), baixado depois da 1ª tela
    (`D.extrasPromessa`; tabela do jogo, ficha do adversário e carreira esperam por ele); fetch com `cache: "no-cache"`
    (revalida). 1ª carga 198 → 134 KB gzip.
  - Páginas por jogo `site/jogo/<id>.html` (`coleta/paginas.py`, geradas no processar, fora do Git): título/descrição
    próprios (mandante × visitante, gols, xG, pênaltis; futuro: data e chances) para a prévia no WhatsApp/X e Google;
    redirecionam para `?aba=jogos&jogo|proximo=<id>`. + `sitemap.xml`/`robots.txt`. Botão "Compartilhar" na tela do jogo
    (celular: compartilhar do sistema; computador: copia o link). `servidor_local.py` imita o cleanUrls do Firebase.
  - Disputa de pênaltis logo após os 90 (sem prorrogação; Estudiantes 22/10, cobranças nos minutos 91–99) era contada como
    gol: `_cobrancas_da_disputa` = sequência final de pênaltis conferida pelo placar da disputa.
  - Instalável: `manifest.webmanifest` + `site/icones/` (marca; Android e apple-touch-icon).
  - Cadastros manuais (admin → Cadastros): lesões (jogador, motivo, volta prevista) e onde passa cada próximo jogo, no
    Firestore `manual/cadastros` (leitura pública, escrita só admin; `site/manual.js` lê por REST com limite de 2,5 s).
    Lesão entra nos desfalques e tira da provável escalação até a volta; transmissão no banner, na lista e na tela do jogo.
    EXIGE publicar as regras do Firestore (`firebase deploy --only firestore:rules`).
  - Testes de regra de negócio com temporada inventada (`tests/front/test_regras.py`): suspensão, pendurado, amarelo de
    outra competição, ausente × volta de suspensão, artilharia, pênaltis, expulsão fora da relação, disputa, sequências.
- Escalação oficial no pré-jogo (04/11/2026): `coletar planejar` chama `verificar_escalacao_oficial` de 90 min antes a 30 min
  depois do início (1 req por execução, até os 2 times terem 11 titulares; a fonte devolve listas vazias antes, confirmado 11 h
  antes do Grêmio). Raw `oficial_<id>` (hora em `_coletado_em` mede quando a fonte publicou) → tabela `escalacao_oficial`, só até
  o jogo ser baixado; `preview.js` troca a provável time a time e tira da lista de desfalques quem está na relação. Só publica
  quando sai novidade. Nas 2 h finais o detalhe do jogo renova com 1 h+ (antes a última renovação era cerca de 5h10 antes do início).
- Avisos e correções de 04/11/2026: execução reserva roda `coletar conferir` e abre a issue "A coleta do datafla parou" (label
  `coleta-parada`, fecha sozinha) se o último disparo externo tem 2 h+ ou um jogo com 8 h+ de início não foi baixado. Site confere
  a cada 5 min e ao voltar para a tela se `meta.coletado_em` mudou e oferece "Atualizar" (`conferirNovidade`, não recarrega sozinho).
  Bloqueados somam ao `shotsTotal` só se aproximam do total do time (a lista de chutes pode trazer a disputa de pênaltis; a regra
  antiga perdia 28 finalizações do Flamengo em 5 jogos). Pênaltis sem prorrogação têm `duracao` 90 (box-score abaixo de 100 min).
  Validação: 47 apontamentos, quase todos limitação da fonte (Carioca antigo, jogos sem jogadores, acréscimos, Vasco 29/10 com 87 min).
- Escalação do Grêmio (04/11/2026) capturada às 19h, mas nunca publicada: os testes de front-end falharam na execução das 22:00 UTC
  (`test_cadastros_manuais_aparecem_no_site` cadastrava como lesionado um titular que estava na relação oficial; em 30/10 falhou
  com Vasco × Flamengo em andamento) e as execuções seguintes não tinham novidade. Agora: falha nos testes de front-end numa
  coleta só libera a publicação ("Liberar a publicação") se o código for igual ao do último push aprovado (o teste do painel
  segue barrando; o aviso abre); "Decidir se publica" publica de novo quando a coleta anterior falhou (push falho não). Para reproduzir uma falha: worktree no commit de dados + `clock.set_system_time`.
- Revisão de código de 11/11/2026 (corrigido): empate na artilharia comparava o texto ("4 (4)" × "4"); clima com "day/night"
  em inglês (`traduzClima`); pênaltis no cabeçalho e no título de compartilhar; xG/xA, "G − xG" e por 90 só sobre os jogos com
  xG do jogador (`min_<campo>`, `golsComXg`; o Carioca não tem xG); "% min." e carga só com jogos que têm jogadores; Em alta/baixa
  só com quem é do clube e jogou um dos 5 últimos; provável: substituto da mesma linha (`posicao` já vem por extenso); "Unknown"
  fora das formações; disputa de pênaltis fora das faixas de minuto; KPIs da ficha sem a base (U20). Coleta: copa sem a final
  continua renovando (`extras._finais`; a fonte cria a final depois das semis); "Final" da 3ª preliminar da Libertadores fora do
  chaveamento; "Round of 64" fora (fase incompleta); abandonado/cancelado não mantém tabela/copa abertas; `tudo` sem jogo na
  temporada nova não falha (virada do ano); jogador com 2 ids juntado por `correcoes.json` → "jogadores".
- Previsão pré-jogo: a fonte gera previsões "pré-jogo" até depois do apito; usar a última com generatedAt <= início.
- Aba **Números** (16/10/2026, `numeros.js`; conferida com a planilha do Rafael "Dados Flamengo temporada 2026.xlsx"):
  artilharia (pênaltis entre parênteses), assistências, G+A, mais utilizados, sem sofrer gol (por goleiro), saiu na
  frente/atrás, viradas (e sofridas), pênaltis a favor/contra, expulsões, amarelos, 2+ gols num jogo, maiores vitórias,
  sequências. Decisões do Rafael: amistosos FORA por padrão (chave "Incluir amistosos"); prorrogação conta pelo resultado
  final; W.O. = vitória 3 × 0 (correção manual em `data/<ano>/correcoes.json`, `coleta/correcoes.py`, status "WO",
  fora de "sem sofrer gol"). Gol contra a favor = placar − gols dos jogadores (Santos 05/04: lance diz gol contra, box-score
  dá ao Pedro, planilha também). Jogo sem box-score (volta da Recopa 27/02) usa gols/assistências dos lances. Expulsão só
  conta se o jogador estava na relação do jogo. Divergências que restam com a planilha (a fonte registra assim): assistências
  Pedro 10 (planilha 9), Varela 3 (2), Plata 3 (2); "Wallace" (Carioca) × "Wallace Yan". Regra `aba_numeros` no Firestore.
- **Publicação**: só depois do Rafael validar no servidor local (`python scripts/servidor_local.py`, porta 8765) — pedido de 16/10/2026.
- Próximos jogos (16/10/2026): aba Jogos com chave "Próximos jogos | Jogos disputados" (`?lista=`; `?jogo=<id>` abre o
  relatório). `coletar proximo` busca para os 3 próximos jogos (o 1º sempre; os demais só nas próximas 3 semanas), do mais
  próximo para o mais distante: `/matches/{id}` (estádio, árbitro, clima, previsão; 6 h para o 1º, 24 h os demais),
  `/head-2-head` (últimos 10 confrontos) e `/last-five-games` do adversário (24 h) → raw `proximo_<id>`, `h2h_<adv>`,
  `forma_<adv>` → tabelas `proximo`, `confrontos`, `forma_adversario`. `planejar` também coleta quando o próximo jogo
  começa em menos de 24 h e a previsão tem 6 h+. Custo: até 9 req por renovação.
- Melhorias de 15/10/2026 (análise geral, itens 1–6): no Git só respostas brutas, fotos e logos; JSON do site,
  CSVs e validação são gerados por `processar` (workflow gera no deploy; `meta.coletado_em` = hora da última coleta,
  mostrada em "atualizado em"). Logos (escudos e competições) copiados para `site/logos/<teams|leagues>/`
  (`coleta/imagens.py`). Resumo no GitHub (`$GITHUB_STEP_SUMMARY`). Tags `og:` + `site/capa.png`
  (de `scripts/capa.html`). Gráficos SVG com `aria-label` = título do cartão + resumo gerado dos dados.
- Itens 7–13 e admin (15/10/2026): `app.js` dividido em módulos por aba (`comum.js` base com `D` via `definirDados`,
  `temporada/jogos/jogadores/elenco/estilo/opiniao.js`; `app.js` = filtros, abas, carregamento). Tabelas grandes do JSON
  em `{colunas, linhas}` (`exportar.compactar`; o site expande em `preparar`): 1,29 MB → 0,5 MB. Teste de fumaça
  `scripts/teste_painel.py` (Chrome/Edge sem janela, todas as abas) roda no workflow antes do deploy.
  Divergências da fonte: `shotsTotal` do jogador em geral não conta chutes bloqueados → somados da lista de chutes (casados por nome,
  `finalizacoes_bloqueadas`), MAS só quando cabem (soma dos jogadores + bloqueados <= chutes da lista): em alguns jogos
  (vários desde set/2026, ex.: Estudiantes 16/10) a fonte já os conta e somar dobrava (27 × 21) — corrigido em 16/10/2026; mais de 11 titulares → os de 0 min viram reservas. Validação: 73 → 21 apontamentos (restam
  amistosos sem jogadores, acréscimos acima da tolerância, lista de chutes × total do time em ~6 times).
- **Admin** (15/10/2026): entrada quase invisível no canto superior direito do topo (ou `#admin`); `admin.js` carregado sob
  demanda com o SDK do Firebase (gstatic 10.14.1). Login Google (Firebase Authentication; o provedor Google precisa estar
  ativado no console). Regras: `admin()` = e-mail do dono verificado; lê/apaga `opinioes`, lê `acessos`.
  Tela própria (16/10/2026, antes era modal): rota `#admin/<seção>` (voltar do navegador sai), menu lateral (abas no celular):
  Visão geral (cartões de situação + pendências: coleta atrasada, falha no workflow, jogos pendentes, cota baixa, opiniões novas),
  Acessos (30 dias + comparação com a semana anterior), Opiniões (filtro por tipo/novas, busca, marcar como lida por mensagem
  ou todas — guardado em localStorage `datafla-admin-lidas`, apagar), Coleta (situação, histórico, execuções, atalhos) e
  Qualidade dos dados (apontamentos da validação por regra, com link para o jogo). Testada com Firebase falso (tests/front/test_admin.py).
  Seção Atualizações: histórico de cada coleta (`data/<ano>/atualizacoes.json`, gravado por `coletar tudo` com motivo,
  origem, jogos novos/recoletados, pendentes e cota; versionado e publicado em `dados/atualizacoes-<ano>.json`) e as
  últimas execuções do workflow pela API pública do GitHub ("nada a coletar" / "coletou e publicou" / falhou).
  Contagem (`acessos.js`): `acessos/<dia>` só com contadores (+1 por regra), sem cookies/dado pessoal; não conta localhost,
  demo nem o navegador onde o admin entrou. Doc de teste `acessos/2000-01-01` ficou no banco (ignorado; apagar pelo console).
  Não feito por decisão: e-mail a cada opinião (exige plano Blaze + Cloud Functions; o selo "nova" cobre) e App Check
  (exige registrar reCAPTCHA no console e carregar o SDK em toda visita; ligar só se aparecer spam).

## Auditoria de 22–23/12/2026

- Virada do ano: o teste do painel barrava a publicação do 1º jogo de 2027 até o Brasileirão entrar no calendário. Agora aceita
  o aviso no lugar da tabela, a temporada só com calendário vai para o site e um aviso leva a ela. Ano pelo horário de Brasília.
- Coleta: erro num jogo não aborta os outros; resposta vazia/parcial não substitui o salvo (`_tentado_em` marca a tentativa);
  jogo que nunca chega é tentado cada vez menos (máx. 18 em 48 h; antes, a cada 15 min).
- Admin: cadastros gravados por transação (relê o banco); abre mesmo sem os dados do site; lê 400 dias de acessos.
- Site: falha de rede com "Tentar de novo"; cadastros e dados em paralelo; `modulepreload`; ordenar a Ficha do elenco em qualquer
  tabela; lesão até a volta em Brasília; chances sem NaN antes da 1ª rodada.
- Workflow: chaves só nos passos que chamam as APIs; actions fixas por commit; `alteracoes.csv` versionado (antes se perdia).
- Testes: `ERR_CONNECTION_REFUSED` intermitente era a fila de 5 conexões do servidor de teste.
- Pendente (depende do Rafael): limitar a data em `acessos` nas regras do Firestore; restringir a chave web no console.
