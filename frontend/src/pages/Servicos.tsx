import { FormEvent, useState } from "react";
import { ApiError } from "../api/apiGateway";
import type { Servico, ServicoForm } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import Alerta from "../components/Alerta";
import Campo from "../components/Campo";
import Confirmacao from "../components/Confirmacao";
import Modal from "../components/Modal";
import Tabela from "../components/Tabela";
import { useSalvarServico, useServicos } from "../hooks/useServicos";
import { mensagemErro } from "../lib/erros";
import { moeda } from "../lib/format";

export default function Servicos() {
  const { tem } = useAuth();
  const gestao = tem("GESTAO");
  const { data, isLoading, error } = useServicos();
  const salvar = useSalvarServico();
  const [inativos, setInativos] = useState(false);
  const [edicao, setEdicao] = useState<{ item?: Servico } | null>(null);
  const [alvoAtivo, setAlvoAtivo] = useState<Servico | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);

  const itens = data?.filter((s) => inativos || s.ativo);

  async function confirmarAtivo() {
    if (!alvoAtivo) return;
    try {
      await salvar.mutateAsync({
        id: alvoAtivo.id,
        dados: {
          nome: alvoAtivo.nome,
          descricao: alvoAtivo.descricao,
          preco: alvoAtivo.preco,
          ativo: !alvoAtivo.ativo,
        },
      });
      setAviso(`Serviço "${alvoAtivo.nome}" ${alvoAtivo.ativo ? "inativado" : "reativado"}.`);
      setAlvoAtivo(null);
    } catch { /* erro exibido no modal */ }
  }

  return (
    <section>
      <header className="topo">
        <div>
          <h1>Serviços adicionais</h1>
          <p className="sub">Catálogo de serviços extras disponíveis para lançamento nas reservas.</p>
        </div>
        {gestao && (
          <div className="acoes-topo">
            <button type="button" className="btn btn-primario" onClick={() => setEdicao({})}>Novo serviço</button>
          </div>
        )}
      </header>

      {aviso && <Alerta tipo="sucesso">{aviso}</Alerta>}
      {error && <Alerta>{mensagemErro(error)}</Alerta>}

      <div className="filtros">
        <label className="check">
          <input type="checkbox" checked={inativos} onChange={(e) => setInativos(e.target.checked)} /> Mostrar inativos
        </label>
      </div>

      <Tabela
        legenda="Catálogo de serviços adicionais"
        carregando={isLoading}
        itens={itens}
        chave={(s) => s.id}
        colunas={[
          { cabecalho: "Serviço", celula: (s) => <strong>{s.nome}</strong> },
          { cabecalho: "Descrição", celula: (s) => s.descricao ?? "—" },
          { cabecalho: "Preço", classe: "num", celula: (s) => moeda(s.preco) },
          {
            cabecalho: "Status",
            celula: (s) => s.ativo
              ? <span className="badge badge-ok">Ativo</span>
              : <span className="badge badge-inativa">Inativo</span>,
          },
          ...(gestao ? [{
            cabecalho: "Ações",
            classe: "acoes-celula",
            celula: (s: Servico) => (
              <>
                <button type="button" className="btn btn-pequeno" onClick={() => setEdicao({ item: s })}>Editar</button>{" "}
                <button type="button" className="btn btn-pequeno" onClick={() => { salvar.reset(); setAlvoAtivo(s); }}>
                  {s.ativo ? "Inativar" : "Reativar"}
                </button>
              </>
            ),
          }] : []),
        ]}
      />

      {edicao && (
        <ServicoModal
          item={edicao.item}
          aoFechar={() => setEdicao(null)}
          aoSalvar={(s) => { setEdicao(null); setAviso(`Serviço "${s.nome}" salvo.`); }}
        />
      )}

      {alvoAtivo && (
        <Confirmacao
          titulo={alvoAtivo.ativo ? "Inativar serviço" : "Reativar serviço"}
          perigo={alvoAtivo.ativo}
          confirmarTexto={alvoAtivo.ativo ? "Inativar" : "Reativar"}
          ocupado={salvar.isPending}
          aoConfirmar={confirmarAtivo}
          aoCancelar={() => setAlvoAtivo(null)}
        >
          {salvar.error && <Alerta>{mensagemErro(salvar.error)}</Alerta>}
          <p>
            {alvoAtivo.ativo
              ? `O serviço "${alvoAtivo.nome}" deixará de aparecer para novos lançamentos. Lançamentos anteriores nas reservas são mantidos.`
              : `O serviço "${alvoAtivo.nome}" voltará a ficar disponível para lançamento nas reservas.`}
          </p>
        </Confirmacao>
      )}
    </section>
  );
}

function normalizarDecimal(v: string): string {
  return v.trim().replace(/\./g, "").replace(",", ".");
}

function ServicoModal({ item, aoFechar, aoSalvar }: { item?: Servico; aoFechar(): void; aoSalvar(s: Servico): void }) {
  const salvar = useSalvarServico();
  const [nome, setNome] = useState(item?.nome ?? "");
  const [descricao, setDescricao] = useState(item?.descricao ?? "");
  const [preco, setPreco] = useState(item ? String(item.preco).replace(".", ",") : "");
  const [erros, setErros] = useState<Record<string, string>>({});

  async function enviar(ev: FormEvent) {
    ev.preventDefault();
    const e: Record<string, string> = {};
    const dec = normalizarDecimal(preco);
    if (nome.trim().length < 2) e.nome = "Informe pelo menos 2 caracteres";
    if (dec === "" || Number.isNaN(Number(dec)) || Number(dec) < 0) e.preco = "Informe um preço válido";
    setErros(e);
    if (Object.keys(e).length) return;

    const dados: ServicoForm = {
      nome: nome.trim(),
      descricao: descricao.trim() || null,
      preco: Number(dec).toFixed(2),
      ativo: item?.ativo ?? true,
    };
    try {
      aoSalvar(await salvar.mutateAsync({ id: item?.id, dados }));
    } catch (err) {
      if (err instanceof ApiError && err.campos) setErros(err.campos);
    }
  }

  return (
    <Modal titulo={item ? `Editar serviço "${item.nome}"` : "Novo serviço adicional"} aoFechar={aoFechar} largura={480}>
      <form className="form" onSubmit={enviar} noValidate>
        {salvar.error && <Alerta>{mensagemErro(salvar.error)}</Alerta>}
        <Campo rotulo="Nome" erro={erros.nome}>
          {(id, d) => <input id={id} value={nome} maxLength={80} onChange={(e) => setNome(e.target.value)} aria-describedby={d} />}
        </Campo>
        <Campo rotulo="Preço (R$)" erro={erros.preco} dica={item ? "Não altera lançamentos já feitos nas reservas." : undefined}>
          {(id, d) => <input id={id} inputMode="decimal" placeholder="35,00" value={preco} onChange={(e) => setPreco(e.target.value)} aria-describedby={d} />}
        </Campo>
        <Campo rotulo="Descrição (opcional)" erro={erros.descricao}>
          {(id, d) => <input id={id} value={descricao} maxLength={255} onChange={(e) => setDescricao(e.target.value)} aria-describedby={d} />}
        </Campo>
        <div className="acoes">
          <button type="button" className="btn" onClick={aoFechar}>Cancelar</button>
          <button type="submit" className="btn btn-primario" disabled={salvar.isPending}>
            {salvar.isPending ? "Salvando…" : "Salvar"}
          </button>
        </div>
      </form>
    </Modal>
  );
}