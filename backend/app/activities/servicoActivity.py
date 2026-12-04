from app.activities.baseActivity import BaseActivity


class ServicoActivity(BaseActivity):
    def listar(self, apenas_ativos: bool = False):
        return self._get("/servicos", apenas_ativos=apenas_ativos) if apenas_ativos else self._get("/servicos")

    def criar(self, nome: str, preco: str, descricao: str | None = None, ativo: bool = True):
        corpo: dict = {"nome": nome, "preco": preco, "ativo": ativo}
        if descricao is not None:
            corpo["descricao"] = descricao
        return self._post("/servicos", corpo)

    def atualizar(self, id_: int, nome: str, preco: str, descricao: str | None = None, ativo: bool = True):
        corpo: dict = {"nome": nome, "preco": preco, "ativo": ativo}
        if descricao is not None:
            corpo["descricao"] = descricao
        return self._put(f"/servicos/{id_}", corpo)

    def listar_da_reserva(self, reserva_id: int):
        return self._get(f"/reservas/{reserva_id}/servicos")

    def lancar(self, reserva_id: int, servico_id: int, quantidade: int = 1):
        return self._post(f"/reservas/{reserva_id}/servicos", {"servico_id": servico_id, "quantidade": quantidade})

    def remover(self, reserva_id: int, lancamento_id: int):
        return self._delete(f"/reservas/{reserva_id}/servicos/{lancamento_id}")