from datetime import datetime
from decimal import Decimal

from sqlalchemy import Computed, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.baseModel import Base


class Servico(Base):
    __tablename__ = "servico"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str]
    descricao: Mapped[str | None]
    preco: Mapped[Decimal]
    ativo: Mapped[bool] = mapped_column(default=True)


class LancamentoServico(Base):
    __tablename__ = "lancamento_servico"

    id: Mapped[int] = mapped_column(primary_key=True)
    reserva_id: Mapped[int] = mapped_column(ForeignKey("reserva.id"))
    servico_id: Mapped[int] = mapped_column(ForeignKey("servico.id"))
    quantidade: Mapped[int]
    valor_unitario: Mapped[Decimal]
    valor_total: Mapped[Decimal] = mapped_column(Computed("quantidade * valor_unitario", persisted=True))
    lancado_em: Mapped[datetime] = mapped_column(server_default=func.now())
    lancado_por: Mapped[int] = mapped_column(ForeignKey("usuario.id"))

    servico: Mapped[Servico] = relationship(lazy="joined")