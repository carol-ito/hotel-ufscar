import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/apiGateway";
import type { ContaReserva, NovaReserva, NovoPagamento, Pagamento, Pagina, Reserva } from "../api/types";

export interface FiltroReservas { status: string; entrada_de: string; entrada_ate: string; hospede_id?: number }

export function useReservas(filtro: FiltroReservas, offset: number, limite = 10) {
  return useQuery({
    queryKey: ["reservas", filtro, offset, limite],
    queryFn: () => api<Pagina<Reserva>>("/reservas", { params: { ...filtro, offset, limite } }),
    placeholderData: keepPreviousData,
  });
}

export const useReserva = (id: number) =>
  useQuery({ queryKey: ["reserva", id], queryFn: () => api<Reserva>(`/reservas/${id}`) });

export const useContaReserva = (id: number, habilitado = true) =>
  useQuery({
    queryKey: ["conta-reserva", id],
    queryFn: () => api<ContaReserva>(`/reservas/${id}/conta`),
    enabled: habilitado,
  });

/** Reserva mexe em disponibilidade, mapa e status do quarto: invalida tudo que depende disso. */
function useInvalidarTudo() {
  const qc = useQueryClient();
  return () => Promise.all(["reservas", "reserva", "conta-reserva", "disponibilidade", "mapa", "acomodacoes"]
    .map((k) => qc.invalidateQueries({ queryKey: [k] })));
}

export function useCriarReserva() {
  const invalidar = useInvalidarTudo();
  return useMutation({
    mutationFn: (dados: NovaReserva) => api<Reserva>("/reservas", { method: "POST", body: dados }),
    onSettled: invalidar,     // também em erro 409: a lista de livres mudou
  });
}

export function useRegistrarPagamento(reservaId: number) {
  const invalidar = useInvalidarTudo();
  return useMutation({
    mutationFn: (dados: NovoPagamento) =>
      api<Pagamento>(`/reservas/${reservaId}/pagamentos`, { method: "POST", body: dados }),
    onSuccess: invalidar,
  });
}

export function useAcaoReserva(id: number) {
  const invalidar = useInvalidarTudo();
  return useMutation({
    mutationFn: (acao:
      | { tipo: "confirmar" }
      | { tipo: "cancelar"; motivo: string }
      | { tipo: "checkin" }
      | { tipo: "checkout" }
      | { tipo: "alterar"; data_entrada: string; data_saida: string; qtd_hospedes: number }) => {
      if (acao.tipo === "confirmar") return api<Reserva>(`/reservas/${id}/confirmar`, { method: "POST" });
      if (acao.tipo === "cancelar") return api<Reserva>(`/reservas/${id}/cancelar`, { method: "POST", body: { motivo: acao.motivo } });
      if (acao.tipo === "checkin") return api<Reserva>(`/reservas/${id}/checkin`, { method: "POST" });
      if (acao.tipo === "checkout") return api<Reserva>(`/reservas/${id}/checkout`, { method: "POST" });
      const { tipo: _tipo, ...dados } = acao;
      return api<Reserva>(`/reservas/${id}`, { method: "PUT", body: dados });
    },
    onSettled: invalidar,
  });
}