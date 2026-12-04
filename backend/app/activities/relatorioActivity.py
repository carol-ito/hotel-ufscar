from app.activities.baseActivity import BaseActivity


class RelatorioActivity(BaseActivity):
    def ocupacao(self, inicio: str, fim: str):
        return self._get("/relatorios/ocupacao", inicio=inicio, fim=fim)

    def faturamento(self, inicio: str, fim: str):
        return self._get("/relatorios/faturamento", inicio=inicio, fim=fim)