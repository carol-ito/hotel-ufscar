from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class OcupacaoAcomodacaoOut(BaseModel):
    acomodacao_id: int
    numero: str
    categoria: str
    diarias_disponiveis: int
    diarias_ocupadas: int
    taxa_ocupacao: Decimal


class RelatorioOcupacaoOut(BaseModel):
    inicio: date
    fim: date
    dias_periodo: int
    total_acomodacoes: int
    total_diarias_disponiveis: int
    total_diarias_ocupadas: int
    taxa_ocupacao_geral: Decimal
    acomodacoes: list[OcupacaoAcomodacaoOut]


class FaturamentoMetodoOut(BaseModel):
    metodo: str
    quantidade: int
    total: Decimal


class RelatorioFaturamentoOut(BaseModel):
    inicio: date
    fim: date
    total_diarias: Decimal
    total_servicos: Decimal
    total_faturado: Decimal
    total_recebido: Decimal
    qtd_reservas: int
    por_metodo: list[FaturamentoMetodoOut]