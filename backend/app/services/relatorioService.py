from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from app.core.errors import RegraDeNegocioError
from app.repositories.relatorioRepository import RelatorioRepository

LIMITE_DIAS_RELATORIO = 366


def _percentual(parte: int, todo: int) -> Decimal:
    if todo <= 0:
        return Decimal("0.00")
    return ((Decimal(parte) * Decimal("100")) / Decimal(todo)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class RelatorioService:
    def __init__(self, repo: RelatorioRepository):
        self.repo = repo

    def _validar_periodo(self, inicio: date, fim: date) -> int:
        if fim <= inicio:
            raise RegraDeNegocioError("A data final deve ser posterior à data inicial.")
        dias = (fim - inicio).days
        if dias > LIMITE_DIAS_RELATORIO:
            raise RegraDeNegocioError(f"O período máximo do relatório é de {LIMITE_DIAS_RELATORIO} dias.")
        return dias

    def ocupacao(self, inicio: date, fim: date) -> dict:
        dias = self._validar_periodo(inicio, fim)
        linhas = self.repo.ocupacao_por_acomodacao(inicio, fim)

        acomodacoes = []
        total_disp = 0
        total_ocup = 0

        for item in linhas:
            ocup = int(item["diarias_ocupadas"])
            total_disp += dias
            total_ocup += ocup
            acomodacoes.append({
                "acomodacao_id": item["acomodacao_id"],
                "numero": item["numero"],
                "categoria": item["categoria"],
                "diarias_disponiveis": dias,
                "diarias_ocupadas": ocup,
                "taxa_ocupacao": _percentual(ocup, dias),
            })

        return {
            "inicio": inicio,
            "fim": fim,
            "dias_periodo": dias,
            "total_acomodacoes": len(acomodacoes),
            "total_diarias_disponiveis": total_disp,
            "total_diarias_ocupadas": total_ocup,
            "taxa_ocupacao_geral": _percentual(total_ocup, total_disp),
            "acomodacoes": acomodacoes,
        }

    def faturamento(self, inicio: date, fim: date) -> dict:
        self._validar_periodo(inicio, fim)
        dados = self.repo.faturamento_periodo(inicio, fim)

        total_diarias = dados["total_diarias"].quantize(Decimal("0.01"))
        total_servicos = dados["total_servicos"].quantize(Decimal("0.01"))
        total_faturado = (total_diarias + total_servicos).quantize(Decimal("0.01"))
        total_recebido = sum((m["total"] for m in dados["por_metodo"]), Decimal("0.00")).quantize(Decimal("0.01"))

        return {
            "inicio": inicio,
            "fim": fim,
            "total_diarias": total_diarias,
            "total_servicos": total_servicos,
            "total_faturado": total_faturado,
            "total_recebido": total_recebido,
            "qtd_reservas": dados["qtd_reservas"],
            "por_metodo": [
                {
                    "metodo": m["metodo"],
                    "quantidade": m["quantidade"],
                    "total": m["total"].quantize(Decimal("0.01")),
                }
                for m in dados["por_metodo"]
            ],
        }