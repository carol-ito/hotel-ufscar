from decimal import Decimal

from app.core.errors import NaoEncontradoError, RegraDeNegocioError
from app.models import METODOS_PAGAMENTO, Pagamento


class PagamentoService:
    """Casos de uso de pagamentos e consulta da conta da reserva."""

    def __init__(self, pagamentos, reservas):
        self.pagamentos = pagamentos
        self.reservas = reservas

    # ---- consultas
    def listar_por_reserva(self, reserva_id: int) -> list[Pagamento]:
        self._obter_reserva(reserva_id)
        return self.pagamentos.listar_da_reserva(reserva_id)

    def obter_conta(self, reserva_id: int) -> dict[str, Decimal | int]:
        self._obter_reserva(reserva_id)
        conta = self.pagamentos.obter_conta(reserva_id)
        if conta is None:
            raise NaoEncontradoError("Conta da reserva não encontrada")
        return conta

    # ---- casos de uso
    def registrar(self, reserva_id: int, dados, usuario_id: int) -> Pagamento:
        reserva = self._obter_reserva(reserva_id)
        if reserva.status == "CANCELADA":
            raise RegraDeNegocioError("Não é possível registrar pagamento para uma reserva cancelada")

        metodo = (dados.metodo or "").strip().upper()
        if metodo not in METODOS_PAGAMENTO:
            raise RegraDeNegocioError("Método de pagamento inválido. Use DINHEIRO, PIX ou CARTAO")

        if dados.valor is None or dados.valor <= 0:
            raise RegraDeNegocioError("O valor do pagamento deve ser maior que zero")

        pagamento = Pagamento(
            reserva_id=reserva_id,
            metodo=metodo,
            valor=dados.valor,
            observacao=dados.observacao,
            registrado_por=usuario_id,
        )
        return self.pagamentos.add(pagamento)

    # ---- apoio
    def _obter_reserva(self, reserva_id: int):
        reserva = self.reservas.get(reserva_id)
        if reserva is None:
            raise NaoEncontradoError("Reserva não encontrada")
        return reserva