from decimal import Decimal

from app.core.errors import NaoEncontradoError, RegraDeNegocioError
from app.domain.reservaObserver import CheckInRealizado, CheckOutRealizado
from app.domain.reservaState import estado_de


class HospedagemService:
    """Casos de uso de hospedagem: check-in e check-out."""

    def __init__(self, reservas, pagamentos, eventos, relogio):
        self.reservas = reservas
        self.pagamentos = pagamentos
        self.eventos = eventos
        self.relogio = relogio

    def checkin(self, reserva_id: int):
        reserva = self._obter_reserva(reserva_id)
        estado = estado_de(reserva)
        estado.exigir("checkin")

        estado.checkin(reserva, self.relogio.agora())
        self.reservas.salvar(reserva)
        self.eventos.publish(CheckInRealizado(reserva.id, reserva.acomodacao_id))
        return reserva

    def checkout(self, reserva_id: int):
        reserva = self._obter_reserva(reserva_id)
        estado = estado_de(reserva)
        estado.exigir("checkout")

        conta = self.pagamentos.obter_conta(reserva_id)
        if conta is not None and Decimal(conta["saldo"]) > 0:
            raise RegraDeNegocioError(
                f"Não é possível realizar o check-out: há saldo em aberto de R$ {Decimal(conta['saldo']):.2f}"
            )

        estado.checkout(reserva, self.relogio.agora())
        self.reservas.salvar(reserva)
        self.eventos.publish(CheckOutRealizado(reserva.id, reserva.acomodacao_id))
        return reserva

    def _obter_reserva(self, reserva_id: int):
        reserva = self.reservas.get(reserva_id)
        if reserva is None:
            raise NaoEncontradoError("Reserva não encontrada")
        return reserva