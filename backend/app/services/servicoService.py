from app.core.errors import ConflitoError, NaoEncontradoError, RegraDeNegocioError
from app.dtos.servicoDTO import NovoLancamentoIn, ServicoIn
from app.models import LancamentoServico, Servico
from app.repositories.reservaRepository import ReservaRepository
from app.repositories.servicoRepository import LancamentoServicoRepository, ServicoRepository


class ServicoService:
    def __init__(self, servico_repo: ServicoRepository, lancamento_repo: LancamentoServicoRepository,
                 reserva_repo: ReservaRepository):
        self.servicos = servico_repo
        self.lancamentos = lancamento_repo
        self.reservas = reserva_repo

    # --- Catálogo de Serviços ---
    def listar(self, apenas_ativos: bool = False) -> list[Servico]:
        return self.servicos.listar(apenas_ativos=apenas_ativos)

    def obter(self, servico_id: int) -> Servico:
        servico = self.servicos.get(servico_id)
        if not servico:
            raise NaoEncontradoError("Serviço não encontrado.")
        return servico

    def criar(self, dados: ServicoIn) -> Servico:
        if self.servicos.buscar_por_nome(dados.nome):
            raise ConflitoError("Já existe um serviço cadastrado com este nome.")
        servico = Servico(
            nome=dados.nome,
            descricao=dados.descricao,
            preco=dados.preco,
            ativo=dados.ativo,
        )
        return self.servicos.add(servico)

    def atualizar(self, servico_id: int, dados: ServicoIn) -> Servico:
        servico = self.obter(servico_id)
        existente = self.servicos.buscar_por_nome(dados.nome)
        if existente and existente.id != servico_id:
            raise ConflitoError("Já existe um serviço cadastrado com este nome.")
        servico.nome = dados.nome
        servico.descricao = dados.descricao
        servico.preco = dados.preco
        servico.ativo = dados.ativo
        self.servicos.session.flush()
        return servico

    # --- Lançamentos na Reserva ---
    def listar_da_reserva(self, reserva_id: int) -> list[LancamentoServico]:
        if not self.reservas.get(reserva_id):
            raise NaoEncontradoError("Reserva não encontrada.")
        return self.lancamentos.listar_da_reserva(reserva_id)

    def lancar_na_reserva(self, reserva_id: int, dados: NovoLancamentoIn, usuario_id: int) -> LancamentoServico:
        reserva = self.reservas.get(reserva_id)
        if not reserva:
            raise NaoEncontradoError("Reserva não encontrada.")
        if reserva.status in ("CANCELADA", "ENCERRADA"):
            raise RegraDeNegocioError(f"Não é possível lançar serviços em reserva {reserva.status.lower()}.")

        servico = self.obter(dados.servico_id)
        if not servico.ativo:
            raise RegraDeNegocioError("Este serviço está inativo e não pode ser lançado.")

        lancamento = LancamentoServico(
            reserva_id=reserva_id,
            servico_id=servico.id,
            quantidade=dados.quantidade,
            valor_unitario=servico.preco,
            lancado_por=usuario_id,
        )
        return self.lancamentos.add(lancamento)

    def remover_lancamento(self, reserva_id: int, lancamento_id: int) -> None:
        reserva = self.reservas.get(reserva_id)
        if not reserva:
            raise NaoEncontradoError("Reserva não encontrada.")
        if reserva.status in ("CANCELADA", "ENCERRADA"):
            raise RegraDeNegocioError(f"Não é possível remover serviços de reserva {reserva.status.lower()}.")

        lancamento = self.lancamentos.get(lancamento_id)
        if not lancamento or lancamento.reserva_id != reserva_id:
            raise NaoEncontradoError("Lançamento de serviço não encontrado nesta reserva.")
        self.lancamentos.session.delete(lancamento)
        self.lancamentos.session.flush()