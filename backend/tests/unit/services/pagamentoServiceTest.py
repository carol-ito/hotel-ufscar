from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.core.errors import NaoEncontradoError, RegraDeNegocioError
from app.services.pagamentoService import PagamentoService
from tests.unit.fakes import FakePagamentoRepository, FakeReservaRepository, reserva


def _dados(metodo="PIX", valor=Decimal("100.00"), observacao=None):
    return SimpleNamespace(metodo=metodo, valor=valor, observacao=observacao)


def _setup(status="CONFIRMADA"):
    reservas = FakeReservaRepository()
    r = reservas.add(reserva(status=status))
    pagamentos = FakePagamentoRepository(reservas)
    svc = PagamentoService(pagamentos, reservas)
    return svc, pagamentos, reservas, r


# ---- registrar pagamento
def test_registrar_pagamento_valido_normaliza_metodo_e_salva_dados():
    svc, pagamentos, _, r = _setup()

    p = svc.registrar(r.id, _dados(metodo="  pix ", valor=Decimal("150.00"), observacao="Sinal"), usuario_id=7)

    assert p.id == 1
    assert p.reserva_id == r.id
    assert p.metodo == "PIX"
    assert p.valor == Decimal("150.00")
    assert p.observacao == "Sinal"
    assert p.registrado_por == 7
    assert len(pagamentos.itens) == 1


@pytest.mark.parametrize("metodo", ["DINHEIRO", "PIX", "CARTAO", "cartao", " Dinheiro "])
def test_registrar_aceita_todos_os_metodos_permitidos(metodo):
    svc, _, _, r = _setup()

    p = svc.registrar(r.id, _dados(metodo=metodo, valor=Decimal("50.00")), usuario_id=1)

    assert p.metodo == metodo.strip().upper()


def test_registrar_rejeita_reserva_inexistente():
    svc, _, _, _ = _setup()

    with pytest.raises(NaoEncontradoError, match="Reserva não encontrada"):
        svc.registrar(999, _dados(), usuario_id=1)


def test_registrar_rejeita_reserva_cancelada():
    svc, _, _, r = _setup(status="CANCELADA")

    with pytest.raises(RegraDeNegocioError, match="cancelada"):
        svc.registrar(r.id, _dados(), usuario_id=1)


@pytest.mark.parametrize("metodo", ["", "   ", None, "BOLETO", "CHEQUE", "CRYPTO"])
def test_registrar_rejeita_metodo_invalido(metodo):
    svc, _, _, r = _setup()

    with pytest.raises(RegraDeNegocioError, match="Método de pagamento inválido"):
        svc.registrar(r.id, _dados(metodo=metodo), usuario_id=1)


@pytest.mark.parametrize("valor", [None, Decimal("0.00"), Decimal("-10.00"), 0, -5])
def test_registrar_rejeita_valor_nao_positivo(valor):
    svc, _, _, r = _setup()

    with pytest.raises(RegraDeNegocioError, match="maior que zero"):
        svc.registrar(r.id, _dados(valor=valor), usuario_id=1)


# ---- listar pagamentos
def test_listar_por_reserva_retorna_apenas_da_reserva():
    svc, _, reservas, r1 = _setup()
    r2 = reservas.add(reserva(status="CONFIRMADA"))

    svc.registrar(r1.id, _dados(metodo="PIX", valor=Decimal("80.00")), usuario_id=1)
    svc.registrar(r2.id, _dados(metodo="DINHEIRO", valor=Decimal("120.00")), usuario_id=1)
    svc.registrar(r1.id, _dados(metodo="CARTAO", valor=Decimal("120.00")), usuario_id=1)

    lista = svc.listar_por_reserva(r1.id)

    assert [p.valor for p in lista] == [Decimal("80.00"), Decimal("120.00")]


def test_listar_por_reserva_inexistente_falha():
    svc, _, _, _ = _setup()

    with pytest.raises(NaoEncontradoError, match="Reserva não encontrada"):
        svc.listar_por_reserva(999)


# ---- obter conta e cálculo de saldo
def test_obter_conta_calcula_saldo_com_pagamentos_parciais_e_servicos():
    svc, pagamentos, _, r = _setup()  # valor_total = 200.00
    pagamentos.servicos_por_reserva[r.id] = Decimal("45.00")

    conta_inicial = svc.obter_conta(r.id)
    assert conta_inicial == {
        "reserva_id": r.id,
        "total_diarias": Decimal("200.00"),
        "total_servicos": Decimal("45.00"),
        "total_pago": Decimal("0.00"),
        "saldo": Decimal("245.00"),
    }

    svc.registrar(r.id, _dados(metodo="PIX", valor=Decimal("100.00")), usuario_id=1)
    conta_parcial = svc.obter_conta(r.id)
    assert conta_parcial["total_pago"] == Decimal("100.00")
    assert conta_parcial["saldo"] == Decimal("145.00")

    svc.registrar(r.id, _dados(metodo="CARTAO", valor=Decimal("145.00")), usuario_id=1)
    conta_quitada = svc.obter_conta(r.id)
    assert conta_quitada["total_pago"] == Decimal("245.00")
    assert conta_quitada["saldo"] == Decimal("0.00")


def test_obter_conta_reserva_inexistente_falha():
    svc, _, _, _ = _setup()

    with pytest.raises(NaoEncontradoError, match="Reserva não encontrada"):
        svc.obter_conta(999)


def test_obter_conta_retorna_nao_encontrado_se_repositorio_devolver_none():
    reservas = FakeReservaRepository()
    r = reservas.add(reserva(status="CONFIRMADA"))
    pagamentos_sem_repo = FakePagamentoRepository(reservas_repo=None)
    svc = PagamentoService(pagamentos_sem_repo, reservas)

    with pytest.raises(NaoEncontradoError, match="Conta da reserva não encontrada"):
        svc.obter_conta(r.id)