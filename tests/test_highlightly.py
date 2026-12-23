"""Normalização das respostas da Highlightly (formato conferido com um jogo real de 2026)."""

from datetime import datetime, timedelta, timezone

from coleta import config, highlightly as hl, validar

FLA, ADV = 108861, 106308


def jogador(pid, nome, minutos, reserva=False, gols=0, xg=None, chutes=0):
    return {"id": pid, "name": nome, "position": "Forward", "isCaptain": False, "shirtNumber": pid % 100,
            "isSubstitute": reserva, "minutesPlayed": minutos, "matchRating": "7.10" if minutos else None,
            "offsides": 0, "fullName": nome,
            "statistics": {"goalsScored": gols, "assists": 0, "expectedGoals": xg, "expectedAssists": 0.1,
                           "shotsTotal": chutes, "shotsOnTarget": gols, "passesTotal": 20, "passesSuccessful": 15,
                           "passesAccuracy": "75.00 %", "cardsRed": 0, "cardsSecondYellow": 0, "cardsYellow": 0}}


def partida(placar="2 - 1", fla_em_casa=True, estado="Finished"):
    fla = {"id": FLA, "name": "Flamengo", "logo": None, "shots": [
        {"time": "90+2'", "outcome": "Goal", "goalTarget": "Low Left", "playerName": "Titular 1"}]}
    adv = {"id": ADV, "name": "Fluminense", "logo": "x.png", "shots": []}
    casa, fora = (fla, adv) if fla_em_casa else (adv, fla)
    match = {
        "id": 1, "date": "2026-10-11T20:30:00.000Z", "round": "Regular Season - 30",
        "league": {"id": 61205, "name": "Serie A", "season": 2026},
        "homeTeam": casa, "awayTeam": fora,
        "state": {"clock": 90, "score": {"current": placar, "penalties": None}, "description": estado},
        "venue": {"name": "Maracana Stadium", "city": "Rio de Janeiro", "capacity": "73139"},
        "referee": {"name": "Árbitro"}, "forecast": {"status": "rain", "temperature": "25.74°C"},
        "predictions": {"prematch": [{"probabilities": {"home": "60.00%", "draw": "25.00%", "away": "15.00%"}}]},
        "events": [
            {"team": {"id": FLA}, "time": "90+5", "type": "Goal", "player": "Titular 1", "playerId": 1,
             "assist": "Titular 2", "assistingPlayerId": 2, "substituted": None},
            {"team": {"id": FLA}, "time": "64", "type": "Substitution", "player": "Titular 3", "playerId": 3,
             "substituted": "Reserva 1", "assistingPlayerId": 12, "assist": None},
        ],
        "statistics": [{"team": {"id": FLA}, "statistics": [
            {"displayName": "Expected Goals", "value": 1.68}, {"displayName": "Possession", "value": 0.43},
            {"displayName": "Shots on target", "value": 6}, {"displayName": "Shots off target", "value": 7},
            {"displayName": "Blocked shots", "value": 4}, {"displayName": "Total passes", "value": 425},
            {"displayName": "Successful passes", "value": 378}]}],
    }
    titulares = [jogador(i, f"Titular {i}", 64 if i == 3 else 90, gols=(1 if i == 1 else 0), xg=0.5, chutes=1)
                 for i in range(1, 12)]
    box = [{"team": {"id": FLA}, "players": titulares + [jogador(12, "Reserva 1", 26, reserva=True),
                                                        jogador(13, "Reserva 2", 0, reserva=True)]}]
    return {"match": match, "boxscore": box, "_coletado_em": "2026-10-12T00:00:00+00:00"}


def test_partida_do_ponto_de_vista_do_flamengo():
    config.aplicar_fonte("highlightly")
    p = hl.normalizar([partida("1 - 2", fla_em_casa=False)])["partidas"][0]
    assert (p["mando"], p["gols_pro"], p["gols_contra"], p["resultado"]) == ("Fora", 2, 1, "V")
    assert p["prob_vitoria"] == 0.15 and p["prob_derrota"] == 0.6  # Flamengo é o visitante
    assert p["data_utc"] == "2026-10-11T20:30:00+00:00" and p["temperatura"] == 25.74


def test_jogadores_eventos_e_estatisticas():
    config.aplicar_fonte("highlightly")
    t = hl.normalizar([partida()])
    js = {j["jogador"]: j for j in t["jogadores_partida"]}
    assert js["Reserva 1"]["minutos"] == 26 and js["Reserva 1"]["titular"] is False
    assert js["Reserva 2"]["minutos"] is None  # no banco, não "jogou 0 minutos"
    assert js["Titular 1"]["xg"] == 0.5 and js["Titular 1"]["posicao"] == "F"

    gol, sub = t["eventos"]
    assert (gol["tipo"], gol["minuto"], gol["acrescimo"], gol["assist"]) == ("Goal", 90, 5, "Titular 2")
    assert (sub["tipo"], sub["jogador"], sub["assist"], sub["assist_id"]) == ("subst", "Titular 3", "Reserva 1", 12)

    st = {s["estatistica"]: s["valor"] for s in t["estatisticas_time"]}
    assert st["xg"] == 1.68 and st["posse"] == 0.43 and st["finalizacoes"] == 17
    assert st["passes_pct"] == round(378 / 425, 4)
    assert t["finalizacoes"][0]["minuto"] == 90 and t["finalizacoes"][0]["acrescimo"] == 2


def test_validador_aceita_a_fonte():
    config.aplicar_fonte("highlightly")
    r = validar.validar(hl.normalizar([partida()]))
    regras = {(c["regra"], c["status"]) for c in r["checagens"]}
    assert ("titulares", "ok") in regras and ("substituicoes", "ok") in regras
    assert r["completude"][0]["xg"] is True


def test_jogo_nao_encerrado_sem_resultado():
    config.aplicar_fonte("highlightly")
    p = hl.normalizar([partida(None, estado="Not started")])["partidas"][0]
    assert p["status"] == "NS" and p["resultado"] is None and p["gols_pro"] is None


def test_rodada_em_portugues():
    assert hl.rodada("Regular Season - 30") == "Rodada 30"
    assert hl.rodada("Group Stage - 2") == "Fase de grupos · 2"
    assert hl.rodada("Quarter-finals") == "Quartas de final"
    assert hl.rodada("Algo novo") == "Algo novo"


def test_proximo_jogo_ignora_encerrados_e_adiados():
    from datetime import datetime, timezone
    agora = datetime(2026, 10, 15, 12, tzinfo=timezone.utc)
    jogo = lambda i, data, estado: {"id": i, "date": data, "state": {"description": estado}}
    jogos = [jogo(1, "2026-10-12T20:00:00.000Z", "Finished"), jogo(2, "2026-10-15T10:00:00.000Z", "First half"),
             jogo(3, "2026-10-14T20:00:00.000Z", "Postponed"), jogo(4, "2026-10-18T21:30:00.000Z", "Not started")]
    assert hl.proximo_jogo(jogos, agora)["id"] == 2  # começou há 2 h: ainda é o "próximo" (em andamento)
    assert hl.proximo_jogo(jogos[2:], agora)["id"] == 4
    assert hl.proximo_jogo(jogos[:1], agora) is None


def test_proximos_jogos_prioriza_o_mais_proximo_e_respeita_a_janela(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    agora = datetime(2026, 10, 16, 12, tzinfo=timezone.utc)
    jogos = [_jogo(3, "2026-10-26T23:00:00.000Z"), _jogo(1, "2026-10-18T21:30:00.000Z"),
             _jogo(2, "2026-10-23T00:30:00.000Z"), _jogo(4, "2026-12-20T20:00:00.000Z"), _jogo(9, "2026-10-12T20:00:00.000Z", "Finished")]
    assert [j["id"] for j in hl.proximos_jogos(jogos, agora)] == [1, 2, 3]
    assert [j["id"] for j in hl.proximos_jogos(jogos[3:], agora)] == [4]  # o primeiro entra mesmo fora da janela
    _cenario(tmp_path, monkeypatch, jogos)
    tarefas = hl.tarefas_proximos(jogos, agora)
    assert tarefas[0] == ("proximo_1", "matches/1", {})  # mais próximo primeiro
    assert ("h2h_%d" % ADV, "head-2-head", {"teamIdOne": FLA, "teamIdTwo": ADV}) in tarefas


def test_linhas_proximos_monta_confrontos_e_forma(tmp_path, monkeypatch):
    from coleta.api import salvar_raw
    jogos = [_jogo(1, "2099-10-18T21:30:00.000Z")]
    _cenario(tmp_path, monkeypatch, jogos)
    fim = lambda pid, casa, fora, placar: {"id": pid, "date": "2026-04-19T22:30:00.000Z", "state": {"description": "Finished", "score": {"current": placar}},
                                           "homeTeam": {"id": casa, "name": "A"}, "awayTeam": {"id": fora, "name": "B"}, "league": {"name": "Serie A"}}
    salvar_raw(f"h2h_{ADV}", {"data": [fim(10, ADV, FLA, "2 - 1")], "_coletado_em": "2099-01-01T00:00:00+00:00"}, tmp_path)
    salvar_raw(f"forma_{ADV}", {"data": [fim(11, ADV, 77, "0 - 0")], "_coletado_em": "2099-01-01T00:00:00+00:00"}, tmp_path)
    t = hl.linhas_proximos(jogos)
    assert t["proximo"] == []  # sem detalhe salvo
    assert t["confrontos"][0]["resultado"] == "D" and t["confrontos"][0]["mando"] == "Fora"
    assert t["forma_adversario"][0]["resultado"] == "E" and t["forma_adversario"][0]["adversario_id"] == ADV


def test_planejar_renova_previsao_nas_24h_antes_do_jogo(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    from coleta.api import salvar_raw
    jogos = [_jogo(1, "2026-10-18T21:30:00.000Z")]
    _cenario(tmp_path, monkeypatch, jogos, lista_coletada="2026-10-18T08:00:00+00:00")
    salvar_raw("proximo_1", {"data": {}, "_coletado_em": "2026-10-18T08:00:00+00:00"}, tmp_path)
    assert hl.planejar(datetime(2026, 10, 18, 12, tzinfo=timezone.utc))[0] is False   # previsão com 4 h
    coletar, motivo = hl.planejar(datetime(2026, 10, 18, 14, 30, tzinfo=timezone.utc))  # 6h30, jogo em 7 h
    assert coletar and "24 h" in motivo


def _cenario(tmp_path, monkeypatch, jogos, partidas=(), lista_coletada="2026-10-15T12:00:00+00:00"):
    """Monta lista e partidas salvas numa pasta temporária, como o workflow encontraria."""
    from coleta.api import salvar_raw
    config.aplicar_fonte("highlightly")
    monkeypatch.setattr(config, "RAW_DIR", tmp_path)
    salvar_raw(hl.ARQ_JOGOS, {"data": jogos, "_coletado_em": lista_coletada}, tmp_path)
    for pid, quando in partidas:
        salvar_raw(f"partida_{pid}", {"match": {"id": pid}, "_coletado_em": quando}, tmp_path)


def _jogo(pid, data, estado="Not started"):
    return {"id": pid, "date": data, "state": {"description": estado},
            "homeTeam": {"id": FLA, "name": "Flamengo"}, "awayTeam": {"id": ADV, "name": "Fluminense"}}


def test_planejar_pula_sem_novidade_e_coleta_quando_jogo_termina(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    jogos = [_jogo(1, "2026-10-16T00:30:00.000Z")]  # 21:30 de Brasília
    _cenario(tmp_path, monkeypatch, jogos, lista_coletada="2026-10-15T20:00:00+00:00")  # lista ainda nova
    durante = datetime(2026, 10, 16, 1, 30, tzinfo=timezone.utc)  # 1 h de jogo
    assert hl.planejar(durante)[0] is False
    depois = datetime(2026, 10, 16, 2, 45, tzinfo=timezone.utc)   # 2h15 depois do início
    coletar, motivo = hl.planejar(depois)
    assert coletar and "Fluminense" in motivo


def test_planejar_recoleta_so_na_atualizacao_diaria(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    jogos = [_jogo(1, "2026-10-16T00:30:00.000Z", "Finished")]
    _cenario(tmp_path, monkeypatch, jogos, partidas=[(1, "2026-10-16T03:00:00+00:00")],
             lista_coletada="2026-10-16T03:00:00+00:00")
    assert hl.planejar(datetime(2026, 10, 16, 15, 0, tzinfo=timezone.utc))[0] is False  # 12 h depois: espera o dia
    assert hl.planejar(datetime(2026, 10, 17, 3, 5, tzinfo=timezone.utc))[0] is True    # 24 h: atualização diária
    assert hl._precisa_coletar(jogos[0], datetime(2026, 10, 17, 3, 5, tzinfo=timezone.utc))  # e recoleta o jogo
    # coleta feita 50 h depois do jogo: fora da janela, não recoleta mais
    _cenario(tmp_path, monkeypatch, jogos, partidas=[(1, "2026-10-18T03:00:00+00:00")],
             lista_coletada="2026-10-18T03:00:00+00:00")
    assert not hl._precisa_coletar(jogos[0], datetime(2026, 10, 19, 3, 5, tzinfo=timezone.utc))


def test_planejar_renova_lista_velha_ou_ausente(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    _cenario(tmp_path, monkeypatch, [], lista_coletada="2026-10-15T00:00:00+00:00")
    assert hl.planejar(datetime(2026, 10, 15, 23, 0, tzinfo=timezone.utc))[0] is False
    assert hl.planejar(datetime(2026, 10, 16, 0, 5, tzinfo=timezone.utc))[0] is True
    monkeypatch.setattr(config, "RAW_DIR", tmp_path / "vazio")
    assert hl.planejar(datetime(2026, 10, 15, 13, 0, tzinfo=timezone.utc))[0] is True


def test_planejar_escreve_saida_do_github(tmp_path, monkeypatch):
    saida = tmp_path / "saida.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(saida))
    assert hl.cmd_planejar(forcar=True) == 0
    assert saida.read_text(encoding="utf-8") == "coletar=true\nmotivo=coleta forçada\n"


def test_planejar_e_situacao_escrevem_resumo_do_github(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    jogos = [_jogo(1, "2026-10-10T20:00:00.000Z", "Finished"), _jogo(2, "2026-10-12T20:00:00.000Z", "Finished")]
    _cenario(tmp_path, monkeypatch, jogos, partidas=[(1, "2026-10-11T00:00:00+00:00")])
    assert hl.situacao_coleta() == {"encerrados": 2, "baixados": 1, "pendentes": 1}
    resumo = tmp_path / "resumo.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(resumo))
    monkeypatch.setattr(hl, "planejar", lambda: (False, "nada a coletar agora"))
    hl.cmd_planejar()
    assert resumo.read_text(encoding="utf-8") == "**Pular:** nada a coletar agora.\n"


def test_chutes_bloqueados_entram_nas_finalizacoes_do_jogador():
    m = {"homeTeam": {"id": FLA, "shots": [{"outcome": "Blocked", "playerName": "Leo Pereira"},
                                            {"outcome": "Blocked", "playerName": "Leo Pereira"},
                                            {"outcome": "Saved", "playerName": "Leo Pereira"},
                                            {"outcome": "Blocked", "playerName": "Ninguém"}]},
         "awayTeam": {"id": ADV, "shots": []}}
    jogadores = [{"id": 1, "name": "L. Pereira", "fullName": "Leonardo Pereira"}, {"id": 2, "name": "Pedro", "fullName": "Pedro Guilherme"}]
    # jogadores sem shotsTotal (0) + 3 bloqueados <= 4 chutes: os bloqueados faltam e são somados
    assert hl._bloqueadas_por_jogador(m, FLA, jogadores) == ({1: 2}, True)  # sem dono conhecido: não é atribuído


def test_chutes_bloqueados_nao_somam_quando_a_fonte_ja_contou():
    """Estudiantes 16/10: shotsTotal dos jogadores já somava os 21 chutes da lista (6 bloqueados incluídos)."""
    chutes = [{"outcome": "Blocked", "playerName": "Leo Pereira"}] * 2 + [{"outcome": "Missed", "playerName": "Pedro"}] * 2
    m = {"homeTeam": {"id": FLA, "shots": chutes}, "awayTeam": {"id": ADV, "shots": []}}
    jogadores = [{"id": 1, "name": "L. Pereira", "fullName": "Leonardo Pereira", "statistics": {"shotsTotal": 2}},
                 {"id": 2, "name": "Pedro", "fullName": "Pedro Guilherme", "statistics": {"shotsTotal": 2}}]
    bloqueadas, somar = hl._bloqueadas_por_jogador(m, FLA, jogadores)
    assert bloqueadas == {1: 2} and somar is False  # 4 + 2 > 4 chutes: a fonte já contou; a coluna Bloq continua


def test_titulares_a_mais_sem_minutos_voltam_para_o_banco():
    linhas = [{"jogador_id": k, "titular": True, "minutos": 90} for k in range(11)] + [{"jogador_id": 99, "titular": True, "minutos": 0}]
    hl._corrigir_titulares(linhas)
    assert sum(l["titular"] for l in linhas) == 11 and linhas[-1]["minutos"] is None
    normais = [{"jogador_id": 0, "titular": True, "minutos": 0}] + [{"jogador_id": k, "titular": True, "minutos": 90} for k in range(1, 11)]
    hl._corrigir_titulares(normais)
    assert normais[0]["titular"]  # com 11 titulares nada muda (expulso no início, por exemplo)


def test_titulares_a_mais_usa_substituicoes_e_minutos():
    # time alternativo: a fonte marca todos como titulares (caso real do Carioca de janeiro)
    linhas = [{"jogador_id": k, "titular": True, "minutos": 90} for k in range(9)]
    linhas += [{"jogador_id": 20, "titular": True, "minutos": 61},   # saiu (começou jogando)
               {"jogador_id": 21, "titular": True, "minutos": 82},
               {"jogador_id": 30, "titular": True, "minutos": 47},   # entrou numa substituição
               {"jogador_id": 31, "titular": True, "minutos": 17},   # entrou (sem lance de substituição)
               {"jogador_id": 32, "titular": True, "minutos": 0}]    # não jogou
    hl._corrigir_titulares(linhas, entraram={30}, sairam={20})
    titulares = {l["jogador_id"] for l in linhas if l["titular"]}
    assert titulares == set(range(9)) | {20, 21}


def test_placar_trocado_pela_fonte_e_corrigido_pelos_lances():
    gol = lambda tid, tipo="Goal", t="10'": {"type": tipo, "team": {"id": tid}, "time": t}
    m = {"homeTeam": {"id": ADV}, "awayTeam": {"id": FLA},
         "state": {"score": {"current": "3 - 0", "penalties": None}}, "events": [gol(FLA), gol(FLA), gol(FLA, "Penalty")]}
    assert hl.placar(m) == (0, 3)
    m["events"] = [gol(ADV), gol(ADV), gol(FLA, "Own Goal")]  # gol contra conta para quem se beneficiou
    assert hl.placar(m) == (3, 0)
    final = {"homeTeam": {"id": FLA}, "awayTeam": {"id": ADV}, "state": {"score": {"current": "0 - 0", "penalties": "5 - 4"}},
             "events": [gol(FLA, "Penalty", "120+1'"), gol(ADV, "Missed Penalty", "120+2'")]}
    assert hl.placar(final) == (0, 0)
    assert [e["tipo"] for e in hl.linhas_eventos({**final, "id": 1, "events": [{**e, "team": {"id": FLA, "name": "x"}} for e in final["events"]]}, FLA)] == ["Shootout", "Shootout"]

def test_historico_registra_jogos_novos_e_recoletados(tmp_path, monkeypatch):
    import json
    jogos = [_jogo(1, "2026-10-10T20:00:00.000Z", "Finished"), _jogo(2, "2026-10-12T20:00:00.000Z", "Finished")]
    _cenario(tmp_path, monkeypatch, jogos, partidas=[(1, "2026-10-11T00:00:00+00:00"), (2, "2026-10-13T00:00:00+00:00")])
    monkeypatch.setattr(config, "PASTA_TEMPORADA", tmp_path)
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    monkeypatch.setenv("FLA_MOTIVO", "jogo contra Fluminense já terminou")
    antes = {"1": "2026-10-10T23:00:00+00:00"}  # 1 foi recoletado; 2 é novo
    item = hl.registrar_atualizacao(antes, None)
    assert [j["adversario"] for j in item["novos"]] == ["Fluminense"]
    assert len(item["recoletados"]) == 1 and item["pendentes"] == 0
    assert item["origem"] == "disparo externo / manual" and item["motivo"].startswith("jogo contra")
    salvo = json.loads((tmp_path / hl.ARQ_HISTORICO).read_text(encoding="utf-8"))
    assert salvo == [item]


def test_gols_e_assistencias_vem_dos_lances_quando_o_box_score_falha():
    m = {"state": {"score": {"penalties": None}}, "events": [
        {"type": "Goal", "team": {"id": FLA}, "playerId": 1, "assistingPlayerId": 2, "time": "10'"},
        {"type": "Penalty", "team": {"id": FLA}, "playerId": 1, "time": "50'"},
        {"type": "Goal", "team": {"id": ADV}, "playerId": 9, "time": "60'"}]}
    linhas = [{"jogador_id": 1, "gols": 0, "assistencias": 0}, {"jogador_id": 2, "gols": 0, "assistencias": 0}]
    hl._completar_gols_pelos_lances(m, FLA, linhas)
    assert [(l["gols"], l["assistencias"]) for l in linhas] == [(2, 0), (0, 1)]
    certo = [{"jogador_id": 1, "gols": 2, "assistencias": 0}, {"jogador_id": 2, "gols": 0, "assistencias": 1}]
    hl._completar_gols_pelos_lances(m, FLA, certo)  # box-score completo: nada muda
    assert [(l["gols"], l["assistencias"]) for l in certo] == [(2, 0), (0, 1)]


def test_nome_do_arbitro_sem_virgula():
    assert hl.nome_arbitro("Benitez, Juan Gabriel") == "Juan Gabriel Benitez"
    assert hl.nome_arbitro("Pereira Sampaio, Wilton") == "Wilton Pereira Sampaio"
    assert hl.nome_arbitro("Anderson Daronco") == "Anderson Daronco" and hl.nome_arbitro(None) is None


def test_previsao_pre_jogo_ignora_as_geradas_depois_do_inicio():
    prev = lambda quando, casa: {"generatedAt": quando, "probabilities": {"home": f"{casa}%", "draw": "30%", "away": f"{70 - casa}%"}}
    m = {"date": "2026-01-15T00:30:00.000Z", "predictions": {"prematch": [
        prev("2026-01-14T03:00:00.000Z", 45), prev("2026-01-15T00:00:00.000Z", 49), prev("2026-01-15T03:00:00.000Z", 41)]}}
    assert hl._probabilidades(m, "homeTeam")[0] == 0.49  # a das 03:00 (depois do jogo) fica de fora


def test_proximos_pedem_a_escalacao_do_ultimo_jogo_do_adversario(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    from coleta.api import salvar_raw
    jogos = [_jogo(1, "2026-10-18T21:30:00.000Z")]
    _cenario(tmp_path, monkeypatch, jogos)
    salvar_raw(f"forma_{ADV}", {"data": [{"id": 50, "date": "2026-10-01T20:00:00.000Z"}, {"id": 51, "date": "2026-10-11T20:00:00.000Z"}],
                                "_coletado_em": "2026-10-16T00:00:00+00:00"}, tmp_path)
    tarefas = hl.tarefas_proximos(jogos, datetime(2026, 10, 16, 12, tzinfo=timezone.utc))
    assert ("escalacao_51", "lineups/51", {}) in tarefas      # o mais recente
    salvar_raw("escalacao_51", {"data": {}, "_coletado_em": "x"}, tmp_path)
    assert ("escalacao_51", "lineups/51", {}) not in hl.tarefas_proximos(jogos, datetime(2026, 10, 16, 12, tzinfo=timezone.utc))


def test_disputa_de_penaltis_direto_apos_os_90():
    """Estudiantes × Flamengo 22/10/2026: sem prorrogação, a fonte manda as cobranças nos minutos 91–99."""
    pen = lambda minuto, tipo: {"time": str(minuto), "type": tipo, "team": {"id": FLA}}
    jogo = pen(30, "Penalty")  # pênalti no tempo normal: é gol
    disputa = [pen(91, "Penalty"), pen(92, "Penalty"), pen(93, "Missed Penalty"), pen(95, "Penalty"), pen(96, "Penalty")]
    m = {"state": {"score": {"current": "1 - 1", "penalties": "2 - 2"}},
         "events": [jogo, {"time": "60", "type": "Goal", "team": {"id": FLA}}, *disputa]}
    assert not hl._eh_disputa(m, jogo)
    assert all(hl._eh_disputa(m, e) for e in disputa)
    m["state"]["score"]["penalties"] = None  # sem disputa: nenhum pênalti é cobrança
    assert not any(hl._eh_disputa(m, e) for e in disputa)


def _lineup(n=11):
    jogadores = [{"id": i, "name": f"J{i}", "number": i, "position": "Midfielder"} for i in range(1, n + 1)]
    return {"formation": "4-3-3" if n else "Unknown", "initialLineup": [jogadores] if n else [], "substitutes": []}


class _ClienteFalso:
    respostas = []
    chamadas = 0

    def __init__(self, *a, **k):
        pass

    def get(self, caminho, **k):
        type(self).chamadas += 1
        return type(self).respostas.pop(0)


def _oficial(tmp_path, monkeypatch, respostas):
    jogos = [_jogo(1, "2026-11-04T22:30:00.000Z")]
    _cenario(tmp_path, monkeypatch, jogos, lista_coletada="2026-11-04T18:00:00+00:00")
    _ClienteFalso.respostas, _ClienteFalso.chamadas = list(respostas), 0
    monkeypatch.setattr(hl, "ClienteHighlightly", _ClienteFalso)


def test_escalacao_oficial_so_consulta_na_janela(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    _oficial(tmp_path, monkeypatch, [])
    assert hl.verificar_escalacao_oficial(datetime(2026, 11, 4, 20, 59, tzinfo=timezone.utc)) is None  # 91 min antes
    assert hl.verificar_escalacao_oficial(datetime(2026, 11, 4, 23, 1, tzinfo=timezone.utc)) is None  # 31 min depois
    assert _ClienteFalso.chamadas == 0


def test_escalacao_oficial_vazia_nao_publica_e_completa_para_de_consultar(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    from coleta.api import ler_raw
    vazio, um_time = {"homeTeam": _lineup(0), "awayTeam": _lineup(0)}, {"homeTeam": _lineup(), "awayTeam": _lineup(0)}
    _oficial(tmp_path, monkeypatch, [vazio, um_time, um_time, {"homeTeam": _lineup(), "awayTeam": _lineup()}])
    agora = datetime(2026, 11, 4, 21, 30, tzinfo=timezone.utc)
    assert hl.verificar_escalacao_oficial(agora) is None and ler_raw("oficial_1") is None
    assert "escalação" in hl.verificar_escalacao_oficial(agora)  # saiu a de um time: já publica
    assert hl.verificar_escalacao_oficial(agora) is None  # sem novidade
    assert hl.verificar_escalacao_oficial(agora)  # saiu a do outro
    n = _ClienteFalso.chamadas
    assert hl.verificar_escalacao_oficial(agora) is None and _ClienteFalso.chamadas == n  # completa: não gasta mais


def test_escalacao_oficial_com_erro_nao_atrapalha_a_coleta(tmp_path, monkeypatch):
    from datetime import datetime, timezone

    class Falha(_ClienteFalso):
        def get(self, *a, **k):
            raise hl.ErroAPI("HTTP 500")

    _oficial(tmp_path, monkeypatch, [])
    monkeypatch.setattr(hl, "ClienteHighlightly", Falha)
    assert hl.verificar_escalacao_oficial(datetime(2026, 11, 4, 21, 30, tzinfo=timezone.utc)) is None


def test_renovacao_perto_do_inicio(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    from coleta.api import salvar_raw
    _cenario(tmp_path, monkeypatch, [_jogo(1, "2026-11-04T22:30:00.000Z")], lista_coletada="2026-11-04T18:00:00+00:00")
    salvar_raw("proximo_1", {"data": {}, "_coletado_em": "2026-11-04T19:00:00+00:00"}, tmp_path)
    assert hl.planejar(datetime(2026, 11, 4, 20, 0, tzinfo=timezone.utc))[0] is False  # 2h30 antes: vale o intervalo de 6 h
    assert hl.planejar(datetime(2026, 11, 4, 21, 0, tzinfo=timezone.utc))[0] is True  # 1h30 antes, dado com 2 h
    salvar_raw("proximo_1", {"data": {}, "_coletado_em": "2026-11-04T20:45:00+00:00"}, tmp_path)
    assert hl.planejar(datetime(2026, 11, 4, 21, 15, tzinfo=timezone.utc))[0] is False  # renovado há 30 min


def test_oficial_vira_tabela_so_ate_o_jogo_ser_baixado(tmp_path, monkeypatch):
    from coleta import extras
    from coleta.api import salvar_raw
    _cenario(tmp_path, monkeypatch, [])
    time_a = {"id": config.TEAM_ID, **_lineup()}
    salvar_raw("oficial_1", {"data": {"homeTeam": time_a, "awayTeam": {"id": 9, **_lineup(0)}}, "_coletado_em": "2026-11-04T21:00:00+00:00"}, tmp_path)
    linhas = extras.linhas_oficiais()
    assert len(linhas) == 11 and linhas[0]["coletado_em"].startswith("2026-11-04T21") and linhas[0]["eh_flamengo"]
    assert extras.linhas_escalacoes()[0] == []  # não se mistura com as escalações dos jogos
    salvar_raw("partida_1", {"match": {"id": 1}, "_coletado_em": "2026-11-05T01:00:00+00:00"}, tmp_path)
    assert extras.linhas_oficiais() == []


def test_chutes_bloqueados_somam_com_lista_um_pouco_menor():
    """Corinthians 13/09: 20 + 13 bloqueados para 32 chutes na lista. Sem somar, faltavam 12 finalizações."""
    chutes = [{"outcome": "Blocked", "playerName": "Leo Pereira"}] * 13 + [{"outcome": "Missed", "playerName": "Pedro"}] * 19
    m = {"homeTeam": {"id": FLA, "shots": chutes}, "awayTeam": {"id": ADV, "shots": []}}
    jogadores = [{"id": 1, "name": "Leo Pereira", "statistics": {"shotsTotal": 20}}]
    assert hl._bloqueadas_por_jogador(m, FLA, jogadores) == ({1: 13}, True)


def _partida_pen(minutos):
    return {**partida("0 - 0", estado="Finished after penalties"), "boxscore": [{"team": {"id": FLA}, "players": [jogador(1, "A", minutos)]}]}


def test_duracao_de_jogo_nos_penaltis_depende_de_ter_havido_prorrogacao():
    assert hl.normalizar([_partida_pen(94)], FLA)["partidas"][0]["duracao"] == 90
    assert hl.normalizar([_partida_pen(122)], FLA)["partidas"][0]["duracao"] == 120


def test_problemas_coleta(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    jogos = [_jogo(1, "2026-11-04T10:00:00.000Z"), _jogo(2, "2026-11-04T15:00:00.000Z")]
    _cenario(tmp_path, monkeypatch, jogos, partidas=[(1, "2026-11-04T12:15:00+00:00")])
    agora = datetime(2026, 11, 4, 18, tzinfo=timezone.utc)
    assert hl.problemas_coleta("2026-11-04T17:45:00Z", agora) == []  # jogo 2 começou há 3 h: ainda pode chegar
    assert "cron-job" in hl.problemas_coleta("2026-11-04T10:00:00Z", agora)[0]
    assert "cron-job" in hl.problemas_coleta("", agora)[0]
    assert "cron-job" in hl.problemas_coleta("null", agora)[0]  # o gh escreve "null" quando não acha execução
    tarde = datetime(2026, 11, 5, 0, tzinfo=timezone.utc)
    assert hl.problemas_coleta("2026-11-04T23:45:00Z", tarde) == ["o jogo contra Fluminense começou há 9 h e não foi baixado"]


def test_chutes_bloqueados_comparam_com_o_total_do_time_quando_existe():
    """Estudiantes 22/10: a lista traz as cobranças da disputa; 13 chutes já com os bloqueados, e o time teve 13."""
    chutes = [{"outcome": "Blocked", "playerName": "Leo Pereira"}] * 5 + [{"outcome": "Missed", "playerName": "Pedro"}] * 13
    estatisticas = [{"team": {"id": FLA}, "statistics": [{"displayName": "Shots on target", "value": 5},
                                                         {"displayName": "Shots off target", "value": 3}, {"displayName": "Blocked shots", "value": 5}]}]
    m = {"homeTeam": {"id": FLA, "shots": chutes}, "awayTeam": {"id": ADV, "shots": []}, "statistics": estatisticas}
    jogadores = [{"id": 1, "name": "Leo Pereira", "statistics": {"shotsTotal": 13}}]
    assert hl._bloqueadas_por_jogador(m, FLA, jogadores)[1] is False


def test_motivo_com_quebra_de_linha_nao_cria_outra_saida(tmp_path, monkeypatch):
    saida = tmp_path / "saida.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(saida))
    monkeypatch.setattr(hl, "planejar", lambda: (False, "jogo contra X\ncoletar=true"))
    monkeypatch.setattr(hl, "verificar_escalacao_oficial", lambda: None)
    hl.cmd_planejar()
    assert saida.read_text(encoding="utf-8").splitlines() == ["coletar=false", "motivo=jogo contra X coletar=true"]


def test_erro_de_rede_vira_erro_da_api(monkeypatch):
    import pytest
    import requests
    from coleta.api import ErroAPI

    class _SessaoSemRede:
        headers = {}

        def get(self, *a, **k):
            raise requests.ConnectionError("sem rede")
    monkeypatch.setattr(hl.time, "sleep", lambda s: None)
    with pytest.raises(ErroAPI) as e:
        hl.ClienteHighlightly(key="x", sessao=_SessaoSemRede()).get("matches/1")
    assert e.value.status is None and not e.value.definitivo


def test_consulta_de_proximo_jogo_que_falha_nao_derruba_as_outras(tmp_path, monkeypatch):
    from coleta.api import ErroAPI, ler_raw
    monkeypatch.setattr(config, "RAW_DIR", tmp_path)
    monkeypatch.setattr(hl, "tarefas_proximos", lambda jogos: [("h2h_9", "head-2-head", {}), ("forma_9", "last-five-games", {})])
    hl.salvar_raw(hl.ARQ_JOGOS, {"data": [], "_coletado_em": "2026-11-20T00:00:00+00:00"})

    class _API:
        restantes_hoje = 90

        def get(self, caminho, **k):
            if caminho == "head-2-head":
                raise ErroAPI("HTTP 404", status=404)
            return {"data": [1]}
    assert hl.cmd_proximo(_API()) == 0
    assert ler_raw("h2h_9") is None and ler_raw("forma_9")["data"] == {"data": [1]}


class _APIDetalhes:
    """Respostas por caminho; um ErroAPI na tabela é lançado."""
    restantes_hoje = 90

    def __init__(self, respostas):
        self.respostas, self.pedidos = respostas, []

    def get(self, caminho, **k):
        self.pedidos.append(caminho)
        r = self.respostas[caminho]
        if isinstance(r, Exception):
            raise r
        return r


def _cenario_detalhes(tmp_path, monkeypatch, *ids):
    monkeypatch.setattr(config, "RELATORIO_DIR", tmp_path / "validacao")
    # o de id maior é o mais recente: baixado primeiro
    _cenario(tmp_path, monkeypatch, [_jogo(i, f"2026-10-{i:02d}T20:00:00.000Z", "Finished") for i in ids])


def test_erro_num_jogo_nao_impede_os_outros(tmp_path, monkeypatch, capsys):
    from coleta.api import ErroAPI, ler_raw
    _cenario_detalhes(tmp_path, monkeypatch, 1, 2, 3)
    box = partida()["boxscore"]
    api = _APIDetalhes({"matches/3": ErroAPI("HTTP 500", status=500),
                        "matches/2": [{"id": 2}], "box-score/2": ErroAPI("HTTP 404", status=404),
                        "matches/1": [{"id": 1}], "box-score/1": box})
    assert hl.cmd_detalhes(api) == 0
    assert ler_raw("partida_3") is None, "fica pendente para a próxima coleta"
    assert ler_raw("partida_2")["boxscore"] == [], "a fonte não tem box-score: o jogo entra sem jogadores"
    assert ler_raw("partida_1")["boxscore"] == box
    assert "HTTP 500" in capsys.readouterr().out, "o erro aparece no log"


def test_cota_esgotada_para_os_detalhes(tmp_path, monkeypatch):
    from coleta.api import ErroAPI
    _cenario_detalhes(tmp_path, monkeypatch, 1, 2)
    api = _APIDetalhes({"matches/2": ErroAPI("HTTP 429", status=429)})
    assert hl.cmd_detalhes(api) == 0
    assert api.pedidos == ["matches/2"]


def test_recoleta_vazia_nao_apaga_o_que_ja_estava_salvo(tmp_path, monkeypatch):
    from coleta.api import ler_raw, salvar_raw
    _cenario_detalhes(tmp_path, monkeypatch, 1)
    boa = partida()
    boa["match"]["date"] = "2026-10-01T20:00:00.000Z"
    salvar_raw("partida_1", {**boa, "_coletado_em": "2026-10-01T22:30:00+00:00"}, tmp_path)
    vazia = {**boa["match"], "events": [], "statistics": []}
    assert hl.cmd_detalhes(_APIDetalhes({"matches/1": [vazia], "box-score/1": []})) == 0
    salvo = ler_raw("partida_1")
    assert salvo["boxscore"] == boa["boxscore"]
    assert salvo["match"]["events"] == boa["match"]["events"] and salvo["match"]["events"]
    assert salvo["_coletado_em"] > "2026-10-02", "a recoleta conta como feita"


def test_jogo_que_nunca_chega_e_tentado_cada_vez_menos(tmp_path, monkeypatch):
    """Adiado que a fonte deixa como "Not started": simula o disparo de 15 em 15 min por 48 h."""
    from coleta.api import salvar_raw
    jogos = [_jogo(1, "2026-10-15T20:00:00.000Z")]
    _cenario(tmp_path, monkeypatch, jogos, lista_coletada="2026-10-15T19:00:00+00:00")
    agora, tentativas = datetime(2026, 10, 15, 22, 15, tzinfo=timezone.utc), []
    for _ in range(4 * 48):
        coletar, motivo = hl.planejar(agora)
        if coletar:
            tentativas.append(agora)
            salvar_raw(hl.ARQ_JOGOS, {"data": jogos, "_coletado_em": agora.isoformat()}, tmp_path)
        agora += timedelta(minutes=15)
    na_1a_hora = [t for t in tentativas if t < datetime(2026, 10, 15, 23, 10, tzinfo=timezone.utc)]
    assert len(na_1a_hora) == 4, "logo depois do apito, toda execução tenta"
    assert len(tentativas) <= 18, f"{len(tentativas)} coletas por um jogo só"


def test_calendario_parcial_nao_apaga_o_salvo(tmp_path, monkeypatch):
    from coleta.api import ler_raw
    salvos = [_jogo(i, f"2026-10-{i:02d}T20:00:00.000Z") for i in range(1, 11)]
    _cenario(tmp_path, monkeypatch, salvos)

    class _API:
        def __init__(self, jogos):
            self.jogos = jogos

        def get(self, caminho, **k):
            return {"data": self.jogos if "homeTeamId" in k else [], "pagination": {"totalCount": len(self.jogos)}}

    hl.cmd_jogos(_API([_jogo(3, "2026-10-03T20:00:00.000Z", "Finished")]))
    lista = ler_raw(hl.ARQ_JOGOS)
    assert len(lista["data"]) == 10 and lista["data"][2]["state"]["description"] == "Finished", "o que veio atualiza"
    assert lista["_coletado_em"].startswith("2026-10-15"), "o painel não diz que está atualizado"
    # tentativa contada: não repete a cada 15 min
    assert hl.planejar(datetime.now(timezone.utc) + timedelta(minutes=15))[0] is False
    hl.cmd_jogos(_API(salvos[:9]))  # um jogo a menos é mudança normal
    assert len(ler_raw(hl.ARQ_JOGOS)["data"]) == 9


def test_temporada_so_com_calendario_vai_para_o_site(tmp_path, monkeypatch):
    """Janeiro, antes da estreia: o calendário já basta para o site mostrar o próximo jogo."""
    from coleta import coletar
    from coleta.api import salvar_raw
    config.aplicar_fonte("highlightly")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    raw = config.FONTES["highlightly"]["raw"]
    salvar_raw(hl.ARQ_JOGOS, {"data": [_jogo(1, "2027-01-11T21:00:00.000Z")]}, tmp_path / "2027" / raw)
    salvar_raw(hl.ARQ_JOGOS, {"data": []}, tmp_path / "2028" / raw)  # lista ainda vazia: nada a mostrar
    assert coletar.temporadas_com_dados() == [2027]
