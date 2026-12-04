import { useState } from "react";
import Alerta from "../components/Alerta";
import Campo from "../components/Campo";
import Tabela from "../components/Tabela";
import { useRelatorioFaturamento, useRelatorioOcupacao } from "../hooks/useRelatorios";
import { mensagemErro } from "../lib/erros";
import { dataBR, moeda } from "../lib/format";

function mesAtual(): { inicio: string; fim: string } {
  const hoje = new Date();
  const ano = hoje.getFullYear();
  const mes = String(hoje.getMonth() + 1).padStart(2, "0");
  const proxMesDate = new Date(ano, hoje.getMonth() + 1, 1);
  const proxAno = proxMesDate.getFullYear();
  const proxMes = String(proxMesDate.getMonth() + 1).padStart(2, "0");
  return {
    inicio: `${ano}-${mes}-01`,
    fim: `${proxAno}-${proxMes}-01`,
  };
}

const NOME_METODO: Record<string, string> = {
  PIX: "PIX",
  CARTAO: "Cartão",
  DINHEIRO: "Dinheiro",
};

export default function Relatorios() {
  const padrao = mesAtual();
  const [inicio, setInicio] = useState(padrao.inicio);
  const [fim, setFim] = useState(padrao.fim);

  const periodoValido = Boolean(inicio && fim && fim > inicio);
  const ocupacao = useRelatorioOcupacao(inicio, fim, periodoValido);
  const faturamento = useRelatorioFaturamento(inicio, fim, periodoValido);

  return (
    <section>
      <header className="topo">
        <div>
          <h1>Relatórios gerenciais</h1>
          <p className="sub">Indicadores de ocupação das acomodações e faturamento por período.</p>
        </div>
      </header>

      <div className="filtros">
        <Campo rotulo="Início do período">
          {(id) => <input id={id} type="date" value={inicio} onChange={(e) => setInicio(e.target.value)} />}
        </Campo>
        <Campo rotulo="Fim do período (exclusivo)">
          {(id) => <input id={id} type="date" value={fim} onChange={(e) => setFim(e.target.value)} />}
        </Campo>
      </div>

      {!periodoValido && (
        <Alerta>A data final deve ser posterior à data inicial.</Alerta>
      )}
      {ocupacao.error && <Alerta>{mensagemErro(ocupacao.error)}</Alerta>}
      {faturamento.error && <Alerta>{mensagemErro(faturamento.error)}</Alerta>}

      {periodoValido && ocupacao.data && faturamento.data && (
        <>
          <p className="dica">
            Período analisado: <strong>{dataBR(inicio)}</strong> até <strong>{dataBR(fim)}</strong> ({ocupacao.data.dias_periodo} {ocupacao.data.dias_periodo === 1 ? "dia" : "dias"}).
          </p>

          <div className="cartoes">
            <dl className="detalhes">
              <dt>Taxa de ocupação geral</dt>
              <dd><strong>{Number(ocupacao.data.taxa_ocupacao_geral).toFixed(2).replace(".", ",")}%</strong></dd>
              <dt>Diárias ocupadas / disponíveis</dt>
              <dd>{ocupacao.data.total_diarias_ocupadas} / {ocupacao.data.total_diarias_disponiveis}</dd>
              <dt>Acomodações ativas</dt>
              <dd>{ocupacao.data.total_acomodacoes}</dd>
            </dl>

            <dl className="detalhes">
              <dt>Faturamento total (diárias + serviços)</dt>
              <dd><strong>{moeda(faturamento.data.total_faturado)}</strong></dd>
              <dt>Diárias ({faturamento.data.qtd_reservas} {faturamento.data.qtd_reservas === 1 ? "reserva" : "reservas"})</dt>
              <dd>{moeda(faturamento.data.total_diarias)}</dd>
              <dt>Serviços adicionais</dt>
              <dd>{moeda(faturamento.data.total_servicos)}</dd>
              <dt>Total recebido (caixa)</dt>
              <dd><strong>{moeda(faturamento.data.total_recebido)}</strong></dd>
            </dl>
          </div>
        </>
      )}

      <h2>Ocupação por acomodação</h2>
      <Tabela
        legenda="Taxa de ocupação por acomodação no período"
        carregando={ocupacao.isLoading}
        itens={ocupacao.data?.acomodacoes}
        chave={(a) => a.acomodacao_id}
        colunas={[
          { cabecalho: "Quarto", celula: (a) => <strong>{a.numero}</strong> },
          { cabecalho: "Categoria", celula: (a) => a.categoria },
          { cabecalho: "Diárias ocupadas", classe: "num", celula: (a) => a.diarias_ocupadas },
          { cabecalho: "Diárias disponíveis", classe: "num", celula: (a) => a.diarias_disponiveis },
          {
            cabecalho: "Taxa de ocupação",
            classe: "num",
            celula: (a) => <strong>{Number(a.taxa_ocupacao).toFixed(2).replace(".", ",")}%</strong>,
          },
        ]}
      />

      <h2>Recebimentos por método de pagamento</h2>
      <Tabela
        legenda="Pagamentos recebidos por método no período"
        carregando={faturamento.isLoading}
        itens={faturamento.data?.por_metodo}
        chave={(m) => m.metodo}
        colunas={[
          { cabecalho: "Método", celula: (m) => <strong>{NOME_METODO[m.metodo] ?? m.metodo}</strong> },
          { cabecalho: "Pagamentos", classe: "num", celula: (m) => m.quantidade },
          { cabecalho: "Total recebido", classe: "num", celula: (m) => <strong>{moeda(m.total)}</strong> },
        ]}
      />
    </section>
  );
}