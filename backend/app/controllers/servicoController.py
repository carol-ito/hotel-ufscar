from fastapi import APIRouter, Depends, Query

from app.core.dependencies import GESTAO, RECEPCAO, get_servico_service, require_role
from app.dtos.servicoDTO import LancamentoServicoOut, NovoLancamentoIn, ServicoIn, ServicoOut

router = APIRouter(tags=["Serviços Adicionais"])
gestao_apenas = require_role(GESTAO)
equipe = require_role(GESTAO, RECEPCAO)


@router.get("/servicos", response_model=list[ServicoOut])
def listar_servicos(apenas_ativos: bool = Query(default=False), _=Depends(equipe),
                    service=Depends(get_servico_service)):
    return [ServicoOut.model_validate(s) for s in service.listar(apenas_ativos=apenas_ativos)]


@router.post("/servicos", response_model=ServicoOut, status_code=201)
def criar_servico(dados: ServicoIn, _=Depends(gestao_apenas), service=Depends(get_servico_service)):
    return ServicoOut.model_validate(service.criar(dados))


@router.put("/servicos/{servico_id}", response_model=ServicoOut)
def atualizar_servico(servico_id: int, dados: ServicoIn, _=Depends(gestao_apenas),
                      service=Depends(get_servico_service)):
    return ServicoOut.model_validate(service.atualizar(servico_id, dados))


@router.get("/reservas/{reserva_id}/servicos", response_model=list[LancamentoServicoOut])
def listar_servicos_reserva(reserva_id: int, _=Depends(equipe), service=Depends(get_servico_service)):
    return [LancamentoServicoOut.model_validate(l) for l in service.listar_da_reserva(reserva_id)]


@router.post("/reservas/{reserva_id}/servicos", response_model=LancamentoServicoOut, status_code=201)
def lancar_servico_reserva(reserva_id: int, dados: NovoLancamentoIn, usuario=Depends(equipe),
                           service=Depends(get_servico_service)):
    return LancamentoServicoOut.model_validate(service.lancar_na_reserva(reserva_id, dados, usuario.id))


@router.delete("/reservas/{reserva_id}/servicos/{lancamento_id}", status_code=204)
def remover_servico_reserva(reserva_id: int, lancamento_id: int, _=Depends(equipe),
                            service=Depends(get_servico_service)):
    service.remover_lancamento(reserva_id, lancamento_id)