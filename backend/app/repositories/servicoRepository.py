from sqlalchemy import func, select

from app.models import LancamentoServico, Servico
from app.repositories.baseRepository import SqlRepository


class ServicoRepository(SqlRepository[Servico]):
    model = Servico

    def listar(self, apenas_ativos: bool = False) -> list[Servico]:
        stmt = select(Servico)
        if apenas_ativos:
            stmt = stmt.where(Servico.ativo.is_(True))
        return list(self.session.scalars(stmt.order_by(Servico.nome.asc())))

    def buscar_por_nome(self, nome: str) -> Servico | None:
        return self.session.scalar(
            select(Servico).where(func.lower(Servico.nome) == nome.strip().lower())
        )


class LancamentoServicoRepository(SqlRepository[LancamentoServico]):
    model = LancamentoServico

    def listar_da_reserva(self, reserva_id: int) -> list[LancamentoServico]:
        return list(self.session.scalars(
            select(LancamentoServico)
            .where(LancamentoServico.reserva_id == reserva_id)
            .order_by(LancamentoServico.lancado_em.asc(), LancamentoServico.id.asc())
        ))