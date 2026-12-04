from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.dtos.comumDTO import Saida, texto_ou_none


class ServicoIn(BaseModel):
    nome: str = Field(min_length=2, max_length=80)
    descricao: str | None = Field(default=None, max_length=255)
    preco: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    ativo: bool = True

    @field_validator("nome", mode="before")
    @classmethod
    def _limpar_nome(cls, v: object) -> object:
        return v.strip() if isinstance(v, str) else v

    _limpar_desc = field_validator("descricao", mode="before")(texto_ou_none)


class ServicoOut(Saida):
    id: int
    nome: str
    descricao: str | None
    preco: Decimal
    ativo: bool


class NovoLancamentoIn(BaseModel):
    servico_id: int = Field(gt=0)
    quantidade: int = Field(default=1, gt=0)


class LancamentoServicoOut(Saida):
    id: int
    reserva_id: int
    servico_id: int
    servico: ServicoOut
    quantidade: int
    valor_unitario: Decimal
    valor_total: Decimal
    lancado_em: datetime
    lancado_por: int