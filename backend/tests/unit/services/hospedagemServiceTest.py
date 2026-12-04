from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.core.errors import NaoEncontradoError, RegraDeNegocioError, TransicaoInvalidaError
from app.domain.reservaObserver import (
    EVENTOS_QUE_ATUALIZAM_STATUS,
    AtualizarStatusAcomodacao,
    CheckInRealizado,
    CheckOutRealizado,
    EventBus,
)
from app.services.hospedagemService import HospedagemService
from app.services.pagamentoService import PagamentoService
from app.services.reservaService import ReservaService
from tests.conftest import RelogioFixo
from tests.unit.fakes import (
    Capturador,
    FakeAcomodacaoRepository,
    FakeHospedeRepository,
    FakePagamentoRepository,
    FakeReservaRepository,
    acomodacao,
)


@pytest.fixture
def ctx():
    hospedes = FakeHospedeRepository()
    reservas = FakeReservaRepository()
    pagamentos = FakePagamentoRepository(reservas)
    acomodacoes = FakeAcomodacaoRepository(acomodacao(1, capacidade=2, valor="100.00"))
    hospedes.add(SimpleNamespace(nome="Ana"))

    bus = EventBus()
    assinante = AtualizarStatusAcomodacao(acomodacoes, reservas, RelogioFixo().hoje)
    for tipo in EVENTOS_QUE_ATUALIZAM_STATUS:
        bus.subscribe(tipo, assinante)
    cap = Capturador(bus, *EVENTOS_QUE_ATUALIZAM_STATUS)

    relogio = RelogioFixo()
    reserva_service = ReservaService(reservas, hospedes, acomodacoes, bus, relogio)
    pagamento_service = PagamentoService(pagamentos, reservas)
    service = HospedagemService(reservas, pagamentos, bus, relogio)

    return SimpleNamespace(
        service=service,
        reserva_service=reserva_service,
        pagamento_service=pagamento_service,
        reservas=reservas,
        pagamentos=pagamentos,
        acomodacoes=acomodacoes,
        eventos=cap.eventos,
    )


def _criar_confirmada(ctx, entrada=date(2026, 11, 6), saida=date(2026, 11, 8)):
    r = ctx.reserva_service.criar(
        SimpleNamespace(hospede_id=1, acomodacao_id=1, data_entrada=entrada, data_saida=saida, qtd_hospedes=2),
        usuario_id=1,
    )
    ctx.reserva_service.confirmar(r.id)
    ctx.eventos.clear()
    return r


class HospedagemServiceTest:
    def test_checkin_em_reserva_confirmada_atualiza_status_quarto_e_publica_evento(self, ctx):
        r = _criar_confirmada(ctx)
        assert ctx.acomodacoes.get(1).status == "RESERVADO"

        atualizada = ctx.service.checkin(r.id)

        assert atualizada.status == "EM_ANDAMENTO"
        assert atualizada.checkin_em is not None
        assert ctx.acomodacoes.get(1).status == "OCUPADO"
        assert [type(e) for e in ctx.eventos] == [CheckInRealizado]
        assert ctx.eventos[0].reserva_id == r.id and ctx.eventos[0].acomodacao_id == 1

    @pytest.mark.parametrize("status_inicial", ["PENDENTE", "EM_ANDAMENTO", "ENCERRADA", "CANCELADA"])
    def test_checkin_bloqueado_fora_do_estado_confirmada(self, ctx, status_inicial):
        r = _criar_confirmada(ctx)
        r.status = status_inicial

        with pytest.raises(TransicaoInvalidaError):
            ctx.service.checkin(r.id)
        assert ctx.eventos == []

    def test_checkin_reserva_inexistente_404(self, ctx):
        with pytest.raises(NaoEncontradoError):
            ctx.service.checkin(999)

    def test_checkout_bloqueado_quando_ha_saldo_em_aberto(self, ctx):
        r = _criar_confirmada(ctx)  # 2 diárias de 100.00 = 200.00
        ctx.service.checkin(r.id)
        ctx.eventos.clear()

        # Pagamento parcial de 150.00 -> resta saldo de 50.00
        ctx.pagamento_service.registrar(
            r.id, SimpleNamespace(metodo="PIX", valor=Decimal("150.00"), observacao=None), usuario_id=1
        )

        with pytest.raises(RegraDeNegocioError) as exc:
            ctx.service.checkout(r.id)

        assert "saldo em aberto" in str(exc.value).lower()
        assert r.status == "EM_ANDAMENTO"
        assert r.checkout_em is None
        assert ctx.acomodacoes.get(1).status == "OCUPADO"
        assert ctx.eventos == []

    def test_checkout_com_conta_quitada_encerra_reserva_libera_quarto_e_publica_evento(self, ctx):
        r = _criar_confirmada(ctx)  # total_diarias = 200.00
        ctx.service.checkin(r.id)
        ctx.pagamentos.servicos_por_reserva[r.id] = Decimal("40.00")  # total = 240.00
        ctx.pagamento_service.registrar(
            r.id, SimpleNamespace(metodo="CARTAO", valor=Decimal("240.00"), observacao="Quitação"), usuario_id=1
        )
        ctx.eventos.clear()

        encerrada = ctx.service.checkout(r.id)

        assert encerrada.status == "ENCERRADA"
        assert encerrada.checkout_em is not None
        assert ctx.acomodacoes.get(1).status == "LIVRE"
        assert [type(e) for e in ctx.eventos] == [CheckOutRealizado]

    @pytest.mark.parametrize("status_inicial", ["PENDENTE", "CONFIRMADA", "ENCERRADA", "CANCELADA"])
    def test_checkout_bloqueado_fora_do_estado_em_andamento(self, ctx, status_inicial):
        r = _criar_confirmada(ctx)
        r.status = status_inicial

        with pytest.raises(TransicaoInvalidaError):
            ctx.service.checkout(r.id)
        assert ctx.eventos == []