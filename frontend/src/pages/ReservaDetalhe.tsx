import { useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import Alerta from "../components/Alerta";
import Campo from "../components/Campo";
import Confirmacao from "../components/Confirmacao";
import DateRangePicker from "../components/DateRangePicker";
import Modal from "../components/Modal";
import StatusBadge from "../components/StatusBadge";
import Tabela from "../components/Tabela";
import { useAcaoReserva, useContaReserva, useRegistrarPagamento, useReserva } from "../hooks/useReservas";
import { useLancarServico, useRemoverServico, useServicos, useServicosReserva } from "../hooks/useServicos";
import { periodoValido } from "../lib/datas";
import { mensagemErro } from "../lib/erros";
import { dataBR, dataHoraBR, documentoBR, moeda } from "../lib/format";
import type { AcaoReserva, ContaReserva, LancamentoServico, MetodoPagamento, Reserva } from "../api/types";

type Dialogo = "confirmar" | "cancelar" | "alterar" | "checkin" | "checkout" | "pagar" | "servico" | null;

export default function ReservaDetalhe() {
  const id = Number(useParams().id);
  const local = useLocation();
  const { data: r, isLoading, error } = useReserva(id);
  const acao = useAcaoReserva(id);
  const pagamento = useRegistrarPagamento(id);
  const lancarServico = useLancarServico(id);
  const removerServico = useRemoverServico(id);
  const [dialogo, setDialogo] = useState<Dialogo>(null);
  const [aviso, setAviso] = useState<string | null>((local.state as { aviso?: string } | null)?.aviso ?? null);

  const habilitaConta = Boolean(r && r.status !== "CANCELADA");
  const { data: conta } = useContaReserva(id, habilitaConta);
  const { data: lancamentos, isLoading: carregandoServicos } = useServicosReserva(id, Boolean(r));
  const saldoAberto = conta ? Number(conta.saldo) > 0 : false;
  const totalGeral = conta ? (Number(conta.total_diarias) + Number(conta.total_servicos)).toFixed(2) : "0.00";

  const abrir = (d: Dialogo) => { acao.reset(); pagamento.reset(); lancarServico.reset(); setDialogo(d); };
  const fechar = () => setDialogo(null);
  const concluir = (msg: string) => { setDialogo(null); setAviso(msg); };

  if (isLoading) return <p className="carregando">Carregando…</p>;
  if (error || !r) return <section><Alerta>{mensagemErro(error)}</Alerta><Link to="/reservas">← Voltar às reservas</Link></section>;

  const pode = (a: AcaoReserva) => r.acoes_permitidas.includes(a);
  const podeEditarConta = r.status !== "CANCELADA" && r.status !== "ENCERRADA";

  return (
    <section>
      <p><Link to="/reservas">← Reservas</Link></p>
      <header className="topo">
        <div><h1>Reserva #{r.id} <StatusBadge status={r.status} /></h1><p className="sub">{r.hospede.nome} · quarto {r.acomodacao.numero}</p></div>
        <div className="acoes-topo">
          {pode("alterar") && <button type="button" className="btn" onClick={() => abrir("alterar")}>Alterar</button>}
          {pode("cancelar") && <button type="button" className="btn btn-perigo-contorno" onClick={() => abrir("cancelar")}>Cancelar reserva</button>}
          {podeEditarConta && <button type="button" className="btn" onClick={() => abrir("servico")}>Lançar serviço</button>}
          {podeEditarConta && <button type="button" className="btn" onClick={() => abrir("pagar")}>Registrar pagamento</button>}
          {pode("confirmar") && <button type="button" className="btn btn-primario" onClick={() => abrir("confirmar")}>Confirmar</button>}
          {pode("checkin") && <button type="button" className="btn btn-primario" onClick={() => abrir("checkin")}>Check-in</button>}
          {pode("checkout") && <button type="button" className="btn btn-primario" onClick={() => abrir("checkout")}>Check-out</button>}
        </div>
      </header>
      {aviso && <Alerta tipo="sucesso">{aviso}</Alerta>}
      {removerServico.error && <Alerta>{mensagemErro(removerServico.error)}</Alerta>}
      {r.status === "PENDENTE" && <Alerta tipo="info">Reserva pendente: o período já está bloqueado para outras reservas, mas o quarto só passa a “Reservado” depois de confirmada.</Alerta>}
      {pode("checkout") && saldoAberto && conta && (
        <Alerta>Esta reserva possui saldo em aberto de <strong>{moeda(conta.saldo)}</strong>. Quite o saldo na conta antes de realizar o check-out.</Alerta>
      )}

      <div className="cartoes">
        <dl className="detalhes">
          <dt>Período</dt><dd>{dataBR(r.data_entrada)} → {dataBR(r.data_saida)} ({r.noites} {r.noites === 1 ? "noite" : "noites"})</dd>
          <dt>Hóspedes</dt><dd>{r.qtd_hospedes} de {r.acomodacao.capacidade}</dd>
          <dt>Diária aplicada</dt><dd>{moeda(r.valor_diaria)}</dd>
          <dt>Total das diárias</dt><dd><strong>{moeda(r.valor_total)}</strong></dd>
          {r.motivo_cancelamento && (<><dt>Motivo do cancelamento</dt><dd>{r.motivo_cancelamento}</dd></>)}
        </dl>
        <dl className="detalhes">
          <dt>Hóspede</dt><dd>{r.hospede.nome}<br /><small>{documentoBR(r.hospede.documento_tipo, r.hospede.documento_numero)}</small></dd>
          <dt>Criada em</dt><dd>{dataHoraBR(r.criada_em)}</dd>
          {r.confirmada_em && (<><dt>Confirmada em</dt><dd>{dataHoraBR(r.confirmada_em)}</dd></>)}
          {r.checkin_em && (<><dt>Check-in em</dt><dd>{dataHoraBR(r.checkin_em)}</dd></>)}
          {r.checkout_em && (<><dt>Check-out em</dt><dd>{dataHoraBR(r.checkout_em)}</dd></>)}
          {r.cancelada_em && (<><dt>Cancelada em</dt><dd>{dataHoraBR(r.cancelada_em)}</dd></>)}
        </dl>
        {conta && (
          <dl className="detalhes">
            <dt>Conta · Diárias</dt><dd>{moeda(conta.total_diarias)}</dd>
            <dt>Conta · Serviços adicionais</dt><dd>{moeda(conta.total_servicos)}</dd>
            <dt>Total geral</dt><dd><strong>{moeda(totalGeral)}</strong></dd>
            <dt>Total pago</dt><dd>{moeda(conta.total_pago)}</dd>
            <dt>Saldo em aberto</dt><dd><strong>{moeda(conta.saldo)}</strong></dd>
          </dl>
        )}
      </div>

      <h2>Serviços lançados</h2>
      <Tabela
        legenda="Serviços lançados na reserva"
        carregando={carregandoServicos}
        itens={lancamentos}
        chave={(l) => l.id}
        colunas={[
          { cabecalho: "Serviço", celula: (l) => <strong>{l.servico.nome}</strong> },
          { cabecalho: "Qtd.", classe: "num", celula: (l) => l.quantidade },
          { cabecalho: "Unitário", classe: "num", celula: (l) => moeda(l.valor_unitario) },
          { cabecalho: "Total", classe: "num", celula: (l) => <strong>{moeda(l.valor_total)}</strong> },
          { cabecalho: "Lançado em", celula: (l) => dataHoraBR(l.lancado_em) },
          ...(podeEditarConta ? [{
            cabecalho: "Ações",
            classe: "acoes-celula",
            celula: (l: LancamentoServico) => (
              <button
                type="button"
                className="btn btn-pequeno btn-perigo-contorno"
                disabled={removerServico.isPending}
                onClick={() => removerServico.mutate(l.id, { onSuccess: () => setAviso(`Serviço "${l.servico.nome}" removido da conta.`) })}
              >
                Remover
              </button>
            ),
          }] : []),
        ]}
      />

      {dialogo === "servico" && (
        <LancarServicoModal
          r={r}
          lancar={lancarServico}
          aoFechar={fechar}
          aoConcluir={() => concluir("Serviço lançado na conta da reserva.")}
        />
      )}
      {dialogo === "pagar" && (
        <PagamentoModal r={r} conta={conta} pagamento={pagamento} aoFechar={fechar}
          aoConcluir={() => concluir("Pagamento registrado na conta da reserva.")} />
      )}
      {dialogo === "confirmar" && (
        <Confirmacao titulo="Confirmar reserva" confirmarTexto="Confirmar reserva" ocupado={acao.isPending}
          aoCancelar={fechar} aoConfirmar={() => acao.mutate({ tipo: "confirmar" }, { onSuccess: () => concluir("Reserva confirmada.") })}>
          {acao.error && <Alerta>{mensagemErro(acao.error)}</Alerta>}
          <p>Confirmar a reserva de <strong>{r.hospede.nome}</strong> no quarto {r.acomodacao.numero}, de {dataBR(r.data_entrada)} a {dataBR(r.data_saida)}?</p>
        </Confirmacao>
      )}
      {dialogo === "checkin" && (
        <Confirmacao titulo="Realizar check-in" confirmarTexto="Confirmar check-in" ocupado={acao.isPending}
          aoCancelar={fechar} aoConfirmar={() => acao.mutate({ tipo: "checkin" }, { onSuccess: () => concluir("Check-in realizado. O quarto agora está ocupado.") })}>
          {acao.error && <Alerta>{mensagemErro(acao.error)}</Alerta>}
          <p>Registrar a entrada de <strong>{r.hospede.nome}</strong> no quarto {r.acomodacao.numero}?</p>
        </Confirmacao>
      )}
      {dialogo === "checkout" && (
        <Confirmacao titulo="Realizar check-out" confirmarTexto="Confirmar check-out" ocupado={acao.isPending}
          aoCancelar={fechar} aoConfirmar={() => acao.mutate({ tipo: "checkout" }, { onSuccess: () => concluir("Check-out realizado. O quarto foi liberado.") })}>
          {acao.error && <Alerta>{mensagemErro(acao.error)}</Alerta>}
          {saldoAberto && conta && (
            <Alerta>Atenção: há saldo em aberto de <strong>{moeda(conta.saldo)}</strong> (total {moeda(totalGeral)} · pago {moeda(conta.total_pago)}). O check-out será recusado até que a conta seja quitada.</Alerta>
          )}
          <p>Registrar a saída de <strong>{r.hospede.nome}</strong> do quarto {r.acomodacao.numero} e encerrar a estadia?</p>
        </Confirmacao>
      )}
      {dialogo === "cancelar" && <CancelarModal r={r} acao={acao} aoFechar={fechar} aoConcluir={() => concluir("Reserva cancelada. O período foi liberado.")} />}
      {dialogo === "alterar" && <AlterarModal r={r} acao={acao} aoFechar={fechar} aoConcluir={() => concluir("Reserva alterada.")} />}
    </section>
  );
}

type Acao = ReturnType<typeof useAcaoReserva>;
type RegistroPagamento = ReturnType<typeof useRegistrarPagamento>;
type Lancamento = ReturnType<typeof useLancarServico>;

function LancarServicoModal({ r, lancar, aoFechar, aoConcluir }: {
  r: Reserva; lancar: Lancamento; aoFechar(): void; aoConcluir(): void;
}) {
  const { data: servicos, isLoading } = useServicos(true);
  const [servicoId, setServicoId] = useState("");
  const [quantidade, setQuantidade] = useState("1");

  const selecionado = servicos?.find((s) => String(s.id) === servicoId);
  const qtdNum = Number(quantidade);
  const valido = Boolean(selecionado) && Number.isInteger(qtdNum) && qtdNum >= 1;
  const subtotal = selecionado && valido ? (Number(selecionado.preco) * qtdNum).toFixed(2) : null;

  return (
    <Modal titulo={`Lançar serviço · Reserva #${r.id}`} aoFechar={aoFechar} largura={480}>
      <form className="form" onSubmit={(e) => {
        e.preventDefault();
        if (!valido || !selecionado) return;
        lancar.mutate({ servico_id: selecionado.id, quantidade: qtdNum }, { onSuccess: aoConcluir });
      }}>
        {lancar.error && <Alerta>{mensagemErro(lancar.error)}</Alerta>}
        <Campo rotulo="Serviço">
          {(id) => (
            <select id={id} value={servicoId} disabled={isLoading} onChange={(e) => setServicoId(e.target.value)} required>
              <option value="">{isLoading ? "Carregando…" : "Selecione um serviço…"}</option>
              {servicos?.map((s) => (
                <option key={s.id} value={s.id}>{s.nome} — {moeda(s.preco)}</option>
              ))}
            </select>
          )}
        </Campo>
        <Campo rotulo="Quantidade">
          {(id) => (
            <input id={id} type="number" min={1} max={100} required value={quantidade} onChange={(e) => setQuantidade(e.target.value)} />
          )}
        </Campo>
        {subtotal && <p className="dica">Subtotal a lançar: <strong>{moeda(subtotal)}</strong></p>}
        <div className="acoes">
          <button type="button" className="btn" onClick={aoFechar}>Voltar</button>
          <button type="submit" className="btn btn-primario" disabled={!valido || lancar.isPending}>
            {lancar.isPending ? "Lançando…" : "Lançar na conta"}
          </button>
        </div>
      </form>
    </Modal>
  );
}

function PagamentoModal({ r, conta, pagamento, aoFechar, aoConcluir }: {
  r: Reserva; conta?: ContaReserva; pagamento: RegistroPagamento; aoFechar(): void; aoConcluir(): void;
}) {
  const sugestao = conta && Number(conta.saldo) > 0 ? Number(conta.saldo).toFixed(2) : "";
  const [metodo, setMetodo] = useState<MetodoPagamento>("PIX");
  const [valor, setValor] = useState(sugestao);
  const [observacao, setObservacao] = useState("");
  const numerico = Number(valor.replace(",", "."));
  const valido = Number.isFinite(numerico) && numerico > 0;

  return (
    <Modal titulo={`Registrar pagamento · Reserva #${r.id}`} aoFechar={aoFechar} largura={480}>
      <form className="form" onSubmit={(e) => {
        e.preventDefault();
        if (!valido) return;
        pagamento.mutate(
          { metodo, valor: numerico.toFixed(2), observacao: observacao.trim() || undefined },
          { onSuccess: aoConcluir },
        );
      }}>
        {pagamento.error && <Alerta>{mensagemErro(pagamento.error)}</Alerta>}
        {conta && (
          <p className="dica">Saldo em aberto atual: <strong>{moeda(conta.saldo)}</strong> (já pago: {moeda(conta.total_pago)}).</p>
        )}
        <Campo rotulo="Método de pagamento">
          {(id) => (
            <select id={id} value={metodo} onChange={(e) => setMetodo(e.target.value as MetodoPagamento)}>
              <option value="PIX">PIX</option>
              <option value="CARTAO">Cartão</option>
              <option value="DINHEIRO">Dinheiro</option>
            </select>
          )}
        </Campo>
        <Campo rotulo="Valor (R$)">
          {(id) => (
            <input id={id} type="number" step="0.01" min="0.01" required
              value={valor} onChange={(e) => setValor(e.target.value)} />
          )}
        </Campo>
        <Campo rotulo="Observação (opcional)">
          {(id) => (
            <input id={id} type="text" maxLength={255} placeholder="Ex.: Sinal, quitação no check-out..."
              value={observacao} onChange={(e) => setObservacao(e.target.value)} />
          )}
        </Campo>
        <div className="acoes">
          <button type="button" className="btn" onClick={aoFechar}>Voltar</button>
          <button type="submit" className="btn btn-primario" disabled={!valido || pagamento.isPending}>
            {pagamento.isPending ? "Registrando…" : "Confirmar pagamento"}
          </button>
        </div>
      </form>
    </Modal>
  );
}

function CancelarModal({ r, acao, aoFechar, aoConcluir }: { r: Reserva; acao: Acao; aoFechar(): void; aoConcluir(): void }) {
  const [motivo, setMotivo] = useState("");
  return (
    <Modal titulo="Cancelar reserva" aoFechar={aoFechar} largura={480}>
      <form className="form" onSubmit={(e) => { e.preventDefault(); acao.mutate({ tipo: "cancelar", motivo }, { onSuccess: aoConcluir }); }}>
        {acao.error && <Alerta>{mensagemErro(acao.error)}</Alerta>}
        <p>Cancelar a reserva #{r.id} libera o quarto {r.acomodacao.numero} neste período. Isso não pode ser desfeito.</p>
        <Campo rotulo="Motivo (opcional)">{(id) => <textarea id={id} rows={3} maxLength={255} value={motivo} onChange={(e) => setMotivo(e.target.value)} />}</Campo>
        <div className="acoes">
          <button type="button" className="btn" onClick={aoFechar}>Voltar</button>
          <button type="submit" className="btn btn-perigo" disabled={acao.isPending}>{acao.isPending ? "Cancelando…" : "Cancelar reserva"}</button>
        </div>
      </form>
    </Modal>
  );
}

function AlterarModal({ r, acao, aoFechar, aoConcluir }: { r: Reserva; acao: Acao; aoFechar(): void; aoConcluir(): void }) {
  const [entrada, setEntrada] = useState(r.data_entrada);
  const [saida, setSaida] = useState(r.data_saida);
  const [qtd, setQtd] = useState(String(r.qtd_hospedes));
  const valido = periodoValido(entrada, saida) && Number(qtd) >= 1 && Number(qtd) <= r.acomodacao.capacidade;
  return (
    <Modal titulo="Alterar reserva" aoFechar={aoFechar}>
      <form className="form" onSubmit={(e) => { e.preventDefault(); if (valido) acao.mutate({ tipo: "alterar", data_entrada: entrada, data_saida: saida, qtd_hospedes: Number(qtd) }, { onSuccess: aoConcluir }); }}>
        {acao.error && <Alerta>{mensagemErro(acao.error)}</Alerta>}
        <DateRangePicker entrada={entrada} saida={saida} aoMudar={(e, s) => { setEntrada(e); setSaida(s); }} permitirPassado={entrada === r.data_entrada} />
        <Campo rotulo="Nº de hóspedes" dica={`Esta acomodação comporta até ${r.acomodacao.capacidade}.`}>
          {(id, d) => <input id={id} type="number" min={1} max={r.acomodacao.capacidade} value={qtd} onChange={(e) => setQtd(e.target.value)} aria-describedby={d} />}
        </Campo>
        <p className="dica">A diária de {moeda(r.valor_diaria)} da reserva é mantida; só o total é recalculado.</p>
        <div className="acoes">
          <button type="button" className="btn" onClick={aoFechar}>Voltar</button>
          <button type="submit" className="btn btn-primario" disabled={!valido || acao.isPending}>{acao.isPending ? "Salvando…" : "Salvar alterações"}</button>
        </div>
      </form>
    </Modal>
  );
}