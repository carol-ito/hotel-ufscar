from decimal import Decimal

from sqlalchemy import select, text

from app.models import Pagamento
from app.repositories.baseRepository import SqlRepository


class PagamentoRepository(SqlRepository[Pagamento]):
    model = Pagamento

    def listar_da_reserva(self, reserva_id: int) -> list[Pagamento]:
        return list(self.session.scalars(
            select(Pagamento)
            .where(Pagamento.reserva_id == reserva_id)
            .order_by(Pagamento.pago_em.asc(), Pagamento.id.asc())
        ))

    def obter_conta(self, reserva_id: int) -> dict[str, Decimal | int] | None:
        """Lê a view vw_conta_reserva (usada pela Conta API e pelo check-out)."""
        row = self.session.execute(
            text("""
                SELECT reserva_id, total_diarias, total_servicos, total_pago, saldo
                FROM vw_conta_reserva
                WHERE reserva_id = :reserva_id
            """),
            {"reserva_id": reserva_id},
        ).mappings().first()
        return dict(row) if row is not None else None