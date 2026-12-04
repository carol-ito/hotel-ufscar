from decimal import Decimal

from app.activities.reservaActivity import ReservaActivity
from app.activities.servicoActivity import ServicoActivity


class ServicoTests:
    def test_gestao_cadastra_e_edita_servicos_e_recepcao_nao_cadastra(self, client, gestao, recepcao):
        gestao_srv = ServicoActivity(client, gestao)
        recepcao_srv = ServicoActivity(client, recepcao)

        # RECEPCAO pode listar, mas não pode criar nem editar (403)
        assert recepcao_srv.criar("Lavanderia", "35.00").status_code == 403

        # GESTAO cria serviço com sucesso
        criado = gestao_srv.criar("Café da Manhã Extra", "42.50", "Buffet completo por pessoa")
        assert criado.status_code == 201
        srv = criado.json()
        assert srv["nome"] == "Café da Manhã Extra"
        assert Decimal(srv["preco"]) == Decimal("42.50")
        assert srv["ativo"] is True

        # Nome duplicado (case-insensitive) -> 409
        assert gestao_srv.criar("café da manhã extra", "50.00").status_code == 409

        # GESTAO atualiza preço e status
        editado = gestao_srv.atualizar(srv["id"], "Café da Manhã Extra", "45.00", "Buffet completo", ativo=True)
        assert editado.status_code == 200
        assert Decimal(editado.json()["preco"]) == Decimal("45.00")

        # RECEPCAO consegue listar o catálogo
        lista = recepcao_srv.listar()
        assert lista.status_code == 200
        assert any(item["id"] == srv["id"] for item in lista.json())

    def test_lancar_e_remover_servico_atualiza_conta_da_reserva(self, client, gestao, recepcao, hospede):
        gestao_srv = ServicoActivity(client, gestao)
        recepcao_srv = ServicoActivity(client, recepcao)
        reserva_api = ReservaActivity(client, recepcao)

        # Cria 2 serviços no catálogo
        s1 = gestao_srv.criar("Estacionamento Diário", "30.00").json()
        s2 = gestao_srv.criar("Traslado Aeroporto", "90.00").json()

        # Reserva de 2 noites a R$ 150,00 -> diárias = R$ 300,00
        r = reserva_api.criar(hospede["id"], 1, "2026-12-10", "2026-12-12").json()
        reserva_api.confirmar(r["id"])

        # Lança 2x Estacionamento (R$ 60,00) + 1x Traslado (R$ 90,00) = R$ 150,00
        l1 = recepcao_srv.lancar(r["id"], s1["id"], quantidade=2)
        assert l1.status_code == 201
        assert Decimal(l1.json()["valor_unitario"]) == Decimal("30.00")
        assert Decimal(l1.json()["valor_total"]) == Decimal("60.00")

        l2 = recepcao_srv.lancar(r["id"], s2["id"], quantidade=1)
        assert l2.status_code == 201

        # Verifica impacto na conta (vw_conta_reserva)
        conta = reserva_api.conta(r["id"]).json()
        assert Decimal(conta["total_diarias"]) == Decimal("300.00")
        assert Decimal(conta["total_servicos"]) == Decimal("150.00")
        assert Decimal(conta["saldo"]) == Decimal("450.00")

        # Alterar preço do catálogo depois NÃO altera o valor já lançado
        gestao_srv.atualizar(s1["id"], "Estacionamento Diário", "50.00")
        conta_apos_reajuste = reserva_api.conta(r["id"]).json()
        assert Decimal(conta_apos_reajuste["total_servicos"]) == Decimal("150.00")

        # Remover o lançamento do traslado abate R$ 90,00 da conta
        rem = recepcao_srv.remover(r["id"], l2.json()["id"])
        assert rem.status_code == 204

        conta_final = reserva_api.conta(r["id"]).json()
        assert Decimal(conta_final["total_servicos"]) == Decimal("60.00")
        assert Decimal(conta_final["saldo"]) == Decimal("360.00")

    def test_validacoes_de_lancamento_e_autenticacao(self, client, gestao, recepcao, hospede):
        gestao_srv = ServicoActivity(client, gestao)
        recepcao_srv = ServicoActivity(client, recepcao)
        reserva_api = ReservaActivity(client, recepcao)

        inativo = gestao_srv.criar("Massagem Relaxante", "120.00", ativo=False).json()
        ativo = gestao_srv.criar("Frigobar Água", "8.00", ativo=True).json()
        r = reserva_api.criar(hospede["id"], 1, "2026-12-10", "2026-12-12").json()

        # Serviço inativo ou quantidade inválida -> 422
        assert recepcao_srv.lancar(r["id"], inativo["id"], 1).status_code == 422
        assert recepcao_srv.lancar(r["id"], ativo["id"], 0).status_code == 422

        # Reserva ou serviço inexistente -> 404
        assert recepcao_srv.lancar(999, ativo["id"], 1).status_code == 404
        assert recepcao_srv.lancar(r["id"], 999, 1).status_code == 404

        # Reserva cancelada não aceita lançamento -> 422
        reserva_api.cancelar(r["id"], "Desistência")
        assert recepcao_srv.lancar(r["id"], ativo["id"], 1).status_code == 422

        # Sem autenticação -> 401
        anonimo = ServicoActivity(client)
        assert anonimo.listar().status_code == 401
        assert anonimo.lancar(r["id"], ativo["id"], 1).status_code == 401