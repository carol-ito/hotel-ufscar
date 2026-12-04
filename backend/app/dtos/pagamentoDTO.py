from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.dtos.comumDTO import Saida, texto_ou_none


class NovoPagamentoIn(BaseModel):
    metodo: Literal["DINHEIRO", "PIX", "CARTAO"]
    valor: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    observacao: str | None = Field(default=None, max_length=255)

    _limpar = field_validator("observacao", mode="before")(texto_ou_none)


class PagamentoOut(Saida):
    id: int
    reserva_id: int
    metodo: str
    valor: Decimal
    pago_em: datetime
    observacao: str | None
    registrado_por: int


class ContaReservaOut(BaseModel):
    reserva_id: int
    total_diarias: Decimal
    total_servicos: Decimal
    total_pago: Decimal
    saldo: Decimal