from datetime import date, timedelta
from decimal import Decimal

from app.activities.relatorioActivity import RelatorioActivity
from app.activities.reservaActivity import ReservaActivity
from app.activities.servicoActivity import ServicoActivity


class RelatorioTests:
    def test_acesso_restrito_a_gestao(self, client, gestao, recepcao):
        anonimo = RelatorioActivity(client)
        assert anonimo.ocupacao("2026-12-01", "2026-12-10").status_code == 401
        assert anonimo.faturamento("2026-12-01", "2026-12-10").status_code == 401

        rec_api = RelatorioActivity(client, recepcao)
        assert rec_api.ocupacao("2026-12-01", "2026-12-10").status_code == 403
        assert rec_api.faturamento("2026-12-01", "2026-12-10").status_code == 403

        gestao_api = RelatorioActivity(client, gestao)
        assert gestao_api.ocupacao("2026-12-01", "2026-12-10").status_code == 200
        assert gestao_api.faturamento("2026-12-01", "2026-12-10").status_code == 200

    def test_relatorio_ocupacao_calcula_diarias_e_percentuais(self, client, gestao, recepcao, hospede):
        reserva_api = ReservaActivity(client, recepcao)
        rel_api = RelatorioActivity(client, gestao)

        # Reserva confirmada de 2028-05-10 a 2028-05-15 (5 noites no quarto 1)
        r1 = reserva_api.criar(hospede["id"], 1, "2028-05-10", "2028-05-15").json()
        reserva_api.confirmar(r1["id"])

        # Janela [2028-05-12, 2028-05-22) = 10 dias -> quarto 1 ocupa 3 dias (12, 13, 14) = 30.00%
        resp = rel_api.ocupacao("2028-05-12", "2028-05-22")
        assert resp.status_code == 200
        dados = resp.json()

        assert dados["dias_periodo"] == 10
        assert dados["total_diarias_ocupadas"] == sum(a["diarias_ocupadas"] for a in dados["acomodacoes"])
        quarto_1 = next(a for a in dados["acomodacoes"] if a["acomodacao_id"] == 1)
        assert quarto_1["diarias_disponiveis"] == 10
        assert quarto_1["diarias_ocupadas"] == 3
        assert Decimal(quarto_1["taxa_ocupacao"]) == Decimal("30.00")

    def test_ocupacao_quarto_sem_reserva_no_periodo_fica_em_zero(self, client, gestao, recepcao, hospede):
        """Regressão: LEFT JOIN sem reserva gera NULL e LEAST/GREATEST ignoram NULL -> quarto aparecia 100% ocupado."""
        reserva_api = ReservaActivity(client, recepcao)
        rel_api = RelatorioActivity(client, gestao)

        # Quarto 1: reserva confirmada só em maio (5 noites). Quarto 2: reserva que termina antes do período.
        # Quarto 3: nenhuma reserva. Período analisado: junho de 2028 (30 dias).
        a = reserva_api.criar(hospede["id"], 1, "2028-05-10", "2028-05-15").json()
        reserva_api.confirmar(a["id"])
        b = reserva_api.criar(hospede["id"], 2, "2028-05-20", "2028-05-25").json()
        reserva_api.confirmar(b["id"])
        # Quarto 1 também tem 3 noites dentro de junho: 2028-06-10 a 2028-06-13.
        c = reserva_api.criar(hospede["id"], 1, "2028-06-10", "2028-06-13").json()
        reserva_api.confirmar(c["id"])

        dados = rel_api.ocupacao("2028-06-01", "2028-07-01").json()
        por_id = {x["acomodacao_id"]: x for x in dados["acomodacoes"]}
        assert por_id[1]["diarias_ocupadas"] == 3
        assert por_id[2]["diarias_ocupadas"] == 0          # tem reserva, mas fora do período
        assert por_id[3]["diarias_ocupadas"] == 0          # nunca teve reserva
        assert Decimal(por_id[3]["taxa_ocupacao"]) == Decimal("0.00")
        assert dados["total_diarias_ocupadas"] == 3
        assert dados["total_diarias_disponiveis"] == 30 * len(dados["acomodacoes"])

    def test_ocupacao_ignora_pendente_e_cancelada(self, client, gestao, recepcao, hospede):
        reserva_api = ReservaActivity(client, recepcao)
        rel_api = RelatorioActivity(client, gestao)
        pendente = reserva_api.criar(hospede["id"], 1, "2028-08-10", "2028-08-13").json()
        cancelada = reserva_api.criar(hospede["id"], 2, "2028-08-10", "2028-08-13").json()
        reserva_api.cancelar(cancelada["id"], "teste")
        dados = rel_api.ocupacao("2028-08-01", "2028-09-01").json()
        assert pendente["status"] == "PENDENTE"
        assert dados["total_diarias_ocupadas"] == 0

    def test_relatorio_faturamento_consolida_diarias_servicos_e_pagamentos(self, client, gestao, recepcao, hospede):
        reserva_api = ReservaActivity(client, recepcao)
        servico_api = ServicoActivity(client, gestao)
        rel_api = RelatorioActivity(client, gestao)

        srv = servico_api.criar("Estacionamento", "25.00").json()

        # Reserva confirmada de 2 noites a R$ 150,00 = R$ 300,00
        r = reserva_api.criar(hospede["id"], 1, "2026-12-10", "2026-12-12").json()
        reserva_api.confirmar(r["id"])

        # Lança 2x Estacionamento (R$ 50,00) e paga R$ 200,00 no PIX + R$ 150,00 no CARTAO
        servico_api.lancar(r["id"], srv["id"], quantidade=2)
        reserva_api.pagar(r["id"], "200.00", "PIX")
        reserva_api.pagar(r["id"], "150.00", "CARTAO")

        hoje_real = date.today()
        inicio = min(hoje_real, date(2026, 12, 1)).isoformat()
        fim = (max(hoje_real, date(2026, 12, 31)) + timedelta(days=1)).isoformat()

        resp = rel_api.faturamento(inicio, fim)
        assert resp.status_code == 200
        dados = resp.json()

        assert dados["qtd_reservas"] == 1
        assert Decimal(dados["total_diarias"]) == Decimal("300.00")
        assert Decimal(dados["total_servicos"]) == Decimal("50.00")
        assert Decimal(dados["total_faturado"]) == Decimal("350.00")
        assert Decimal(dados["total_recebido"]) == Decimal("350.00")

        metodos = {m["metodo"]: m for m in dados["por_metodo"]}
        assert Decimal(metodos["PIX"]["total"]) == Decimal("200.00")
        assert Decimal(metodos["CARTAO"]["total"]) == Decimal("150.00")

    def test_validacao_periodo_invalido_422(self, client, gestao):
        rel_api = RelatorioActivity(client, gestao)
        assert rel_api.ocupacao("2026-12-10", "2026-12-10").status_code == 422
        assert rel_api.faturamento("2026-12-15", "2026-12-10").status_code == 422