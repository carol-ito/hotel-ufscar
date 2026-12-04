from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.baseModel import Base

METODOS_PAGAMENTO = ("DINHEIRO", "PIX", "CARTAO")


class Pagamento(Base):
    __tablename__ = "pagamento"

    id: Mapped[int] = mapped_column(primary_key=True)
    reserva_id: Mapped[int] = mapped_column(ForeignKey("reserva.id"))
    metodo: Mapped[str]
    valor: Mapped[Decimal]
    pago_em: Mapped[datetime] = mapped_column(server_default=func.now())
    observacao: Mapped[str | None]
    registrado_por: Mapped[int] = mapped_column(ForeignKey("usuario.id"))