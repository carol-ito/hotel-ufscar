from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import text
from sqlalchemy.orm import Session

TZ_HOTEL = ZoneInfo("America/Sao_Paulo")


class RelatorioRepository:
    def __init__(self, session: Session):
        self.session = session

    def ocupacao_por_acomodacao(self, inicio: date, fim: date) -> list[dict]:
        """Retorna acomodações ativas e suas diárias ocupadas no intervalo semiaberto [inicio, fim)."""
        rows = self.session.execute(
            text("""
                SELECT
                    a.id AS acomodacao_id,
                    a.numero,
                    c.nome AS categoria,
                    -- Sem reserva no período o LEFT JOIN traz r.* = NULL, e LEAST/GREATEST ignoram NULL
                    -- (dariam fim - inicio = quarto 100% ocupado). Por isso o CASE explícito.
                    COALESCE(SUM(
                        CASE WHEN r.id IS NULL THEN 0
                             ELSE GREATEST(0, LEAST(r.data_saida, :fim) - GREATEST(r.data_entrada, :inicio))
                        END
                    ), 0)::int AS diarias_ocupadas
                FROM acomodacao a
                JOIN categoria_acomodacao c ON c.id = a.categoria_id
                LEFT JOIN reserva r
                    ON r.acomodacao_id = a.id
                    AND r.status IN ('CONFIRMADA', 'EM_ANDAMENTO', 'ENCERRADA')
                    AND r.data_entrada < :fim
                    AND r.data_saida > :inicio
                WHERE a.ativo = TRUE
                GROUP BY a.id, a.numero, c.nome
                ORDER BY a.numero ASC
            """),
            {"inicio": inicio, "fim": fim},
        ).mappings().all()
        return [dict(row) for row in rows]

    def faturamento_periodo(self, inicio: date, fim: date) -> dict:
        """Consolida diárias, serviços lançados e pagamentos recebidos no intervalo [inicio, fim)."""
        dt_inicio = datetime.combine(inicio, time.min, tzinfo=TZ_HOTEL)
        dt_fim = datetime.combine(fim, time.min, tzinfo=TZ_HOTEL)

        resumo_reservas = self.session.execute(
            text("""
                SELECT
                    COUNT(*)::int AS qtd_reservas,
                    COALESCE(SUM(valor_total), 0) AS total_diarias
                FROM reserva
                WHERE status IN ('CONFIRMADA', 'EM_ANDAMENTO', 'ENCERRADA')
                  AND data_entrada >= :inicio
                  AND data_entrada < :fim
            """),
            {"inicio": inicio, "fim": fim},
        ).mappings().one()

        total_servicos = self.session.execute(
            text("""
                SELECT COALESCE(SUM(ls.valor_total), 0)
                FROM lancamento_servico ls
                JOIN reserva r ON r.id = ls.reserva_id
                WHERE r.status <> 'CANCELADA'
                  AND ls.lancado_em >= :dt_inicio
                  AND ls.lancado_em < :dt_fim
            """),
            {"dt_inicio": dt_inicio, "dt_fim": dt_fim},
        ).scalar_one()

        metodos = self.session.execute(
            text("""
                SELECT
                    metodo,
                    COUNT(*)::int AS quantidade,
                    COALESCE(SUM(valor), 0) AS total
                FROM pagamento
                WHERE pago_em >= :dt_inicio
                  AND pago_em < :dt_fim
                GROUP BY metodo
                ORDER BY metodo ASC
            """),
            {"dt_inicio": dt_inicio, "dt_fim": dt_fim},
        ).mappings().all()

        return {
            "qtd_reservas": resumo_reservas["qtd_reservas"],
            "total_diarias": Decimal(resumo_reservas["total_diarias"]),
            "total_servicos": Decimal(total_servicos),
            "por_metodo": [
                {
                    "metodo": m["metodo"],
                    "quantidade": m["quantidade"],
                    "total": Decimal(m["total"]),
                }
                for m in metodos
            ],
        }