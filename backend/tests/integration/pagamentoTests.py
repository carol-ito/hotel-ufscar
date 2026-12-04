from decimal import Decimal

from app.activities.reservaActivity import ReservaActivity


class PagamentoTests:
    def test_pagamento_parcial_e_total_atualiza_saldo_da_conta(self, reserva_api, hospede):
        # Reserva de 2 noites na acomodação 1 (R$ 150,00/noite) -> total R$ 300,00
        r = reserva_api.criar(hospede["id"], 1, "2026-12-10", "2026-12-12").json()
        reserva_api.confirmar(r["id"])

        conta0_resp = reserva_api.conta(r["id"])
        assert conta0_resp.status_code == 200
        conta0 = conta0_resp.json()
        assert conta0["reserva_id"] == r["id"]
        assert Decimal(conta0["total_diarias"]) == Decimal("300.00")
        assert Decimal(conta0["total_servicos"]) == Decimal("0.00")
        assert Decimal(conta0["total_pago"]) == Decimal("0.00")
        assert Decimal(conta0["saldo"]) == Decimal("300.00")

        # 1º pagamento parcial (PIX)
        p1 = reserva_api.pagar(r["id"], "120.00", "PIX", "Sinal na confirmação")
        assert p1.status_code == 201
        corpo_p1 = p1.json()
        assert corpo_p1["reserva_id"] == r["id"]
        assert corpo_p1["metodo"] == "PIX"
        assert Decimal(corpo_p1["valor"]) == Decimal("120.00")
        assert corpo_p1["observacao"] == "Sinal na confirmação"
        assert corpo_p1["pago_em"] is not None

        conta1 = reserva_api.conta(r["id"]).json()
        assert Decimal(conta1["total_pago"]) == Decimal("120.00")
        assert Decimal(conta1["saldo"]) == Decimal("180.00")

        # 2º pagamento quitando o restante (CARTAO)
        p2 = reserva_api.pagar(r["id"], "180.00", "CARTAO")
        assert p2.status_code == 201
        assert p2.json()["observacao"] is None

        conta2 = reserva_api.conta(r["id"]).json()
        assert Decimal(conta2["total_pago"]) == Decimal("300.00")
        assert Decimal(conta2["saldo"]) == Decimal("0.00")

    def test_multiplos_metodos_de_pagamento_sao_aceitos(self, reserva_api, hospede):
        r = reserva_api.criar(hospede["id"], 1, "2026-12-10", "2026-12-12").json()

        assert reserva_api.pagar(r["id"], "50.00", "DINHEIRO", "Entrada").status_code == 201
        assert reserva_api.pagar(r["id"], "100.00", "PIX").status_code == 201
        assert reserva_api.pagar(r["id"], "150.00", "CARTAO").status_code == 201

        conta = reserva_api.conta(r["id"]).json()
        assert Decimal(conta["total_pago"]) == Decimal("300.00")
        assert Decimal(conta["saldo"]) == Decimal("0.00")

    def test_validacoes_de_pagamento_422(self, reserva_api, hospede):
        r = reserva_api.criar(hospede["id"], 1, "2026-12-10", "2026-12-12").json()

        # Método inválido
        assert reserva_api.pagar(r["id"], "100.00", "BOLETO").status_code == 422

        # Valor zero ou negativo
        assert reserva_api.pagar(r["id"], "0.00", "PIX").status_code == 422
        assert reserva_api.pagar(r["id"], "-25.00", "DINHEIRO").status_code == 422

        # Reserva cancelada não aceita pagamento
        reserva_api.cancelar(r["id"], "Desistência")
        cancelada = reserva_api.pagar(r["id"], "100.00", "PIX")
        assert cancelada.status_code == 422 and "cancelada" in cancelada.json()["erro"]

    def test_reserva_inexistente_404(self, reserva_api):
        assert reserva_api.pagar(999, "100.00", "PIX").status_code == 404
        assert reserva_api.conta(999).status_code == 404

    def test_autenticacao_e_perfis_recepcao_e_gestao(self, reserva_api, gestao, hospede, client):
        r = reserva_api.criar(hospede["id"], 1, "2026-12-10", "2026-12-12").json()

        # Sem autenticação -> 401 em todos os endpoints
        anonimo = ReservaActivity(client)
        assert anonimo.pagar(r["id"], "50.00", "PIX").status_code == 401
        assert anonimo.conta(r["id"]).status_code == 401

        # Perfil GESTAO também tem acesso a registrar pagamento e consultar conta
        gestao_api = reserva_api.como(gestao)
        assert gestao_api.pagar(r["id"], "150.00", "DINHEIRO").status_code == 201
        assert Decimal(gestao_api.conta(r["id"]).json()["saldo"]) == Decimal("150.00")