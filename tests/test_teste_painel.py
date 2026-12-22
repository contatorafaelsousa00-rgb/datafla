"""O teste do painel barra a publicação: o que ele exige precisa caber no começo da temporada."""

import json
from pathlib import Path

from coleta.exportar import compactar
from scripts import teste_painel as painel

RAIZ = Path(__file__).resolve().parents[1]


def test_com_brasileirao_exige_a_tabela():
    assert painel.esperado_por_aba({"liga": compactar([{"id_partida": 1}])})["classificacao"] == ["<table"]


def test_sem_brasileirao_exige_o_aviso_e_nada_muda_nas_outras_abas():
    abas = painel.esperado_por_aba({"liga": compactar([])})
    assert painel.esperado_por_aba({}) == abas
    assert abas.pop("classificacao") == [painel.SEM_LIGA]
    assert abas == {k: v for k, v in painel.ABAS.items() if k != "classificacao"}
    assert painel.SEM_LIGA in (RAIZ / "site" / "classificacao.js").read_text(encoding="utf-8"), "aviso mudou no site"


def test_le_a_temporada_mais_recente_com_jogos(tmp_path, monkeypatch):
    (tmp_path / "dados").mkdir()
    grava = lambda nome, o: (tmp_path / "dados" / nome).write_text(json.dumps(o), encoding="utf-8")
    grava("temporadas.json", [{"temporada": 2027, "jogos": 0}, {"temporada": 2026, "jogos": 68}])
    grava("2026.json", {"liga": [1]})
    monkeypatch.setattr(painel, "SITE", tmp_path)
    assert painel.dados_da_tela_inicial() == {"liga": [1]}
