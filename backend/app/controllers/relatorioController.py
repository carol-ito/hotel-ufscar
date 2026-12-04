from datetime import date

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import GESTAO, get_relatorio_service, require_role
from app.dtos.relatorioDTO import RelatorioFaturamentoOut, RelatorioOcupacaoOut

router = APIRouter(prefix="/relatorios", tags=["Relatórios Gerenciais"])
gestao_apenas = require_role(GESTAO)


@router.get("/ocupacao", response_model=RelatorioOcupacaoOut)
def relatorio_ocupacao(
    inicio: date = Query(...),
    fim: date = Query(...),
    _=Depends(gestao_apenas),
    service=Depends(get_relatorio_service),
):
    return RelatorioOcupacaoOut(**service.ocupacao(inicio, fim))


@router.get("/faturamento", response_model=RelatorioFaturamentoOut)
def relatorio_faturamento(
    inicio: date = Query(...),
    fim: date = Query(...),
    _=Depends(gestao_apenas),
    service=Depends(get_relatorio_service),
):
    return RelatorioFaturamentoOut(**service.faturamento(inicio, fim))