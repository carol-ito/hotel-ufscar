from fastapi import APIRouter, Depends

from app.core.dependencies import GESTAO, RECEPCAO, get_pagamento_service, require_role
from app.dtos.pagamentoDTO import ContaReservaOut, NovoPagamentoIn, PagamentoOut

router = APIRouter(prefix="/reservas", tags=["Pagamentos e Conta"])
equipe = require_role(GESTAO, RECEPCAO)


@router.post("/{reserva_id}/pagamentos", response_model=PagamentoOut, status_code=201)
def registrar_pagamento(reserva_id: int, dados: NovoPagamentoIn,
                        usuario=Depends(equipe), service=Depends(get_pagamento_service)):
    return PagamentoOut.model_validate(service.registrar(reserva_id, dados, usuario.id))


@router.get("/{reserva_id}/conta", response_model=ContaReservaOut)
def obter_conta(reserva_id: int, _=Depends(equipe), service=Depends(get_pagamento_service)):
    return ContaReservaOut(**service.obter_conta(reserva_id))