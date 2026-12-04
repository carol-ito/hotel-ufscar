import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/apiGateway";
import type { LancamentoServico, NovoLancamentoServico, Servico, ServicoForm } from "../api/types";

export function useServicos(apenasAtivos = false) {
  return useQuery({
    queryKey: ["servicos", { apenasAtivos }],
    queryFn: () => api<Servico[]>("/servicos", apenasAtivos ? { params: { apenas_ativos: true } } : undefined),
  });
}

export function useSalvarServico() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, dados }: { id?: number; dados: ServicoForm }) =>
      id
        ? api<Servico>(`/servicos/${id}`, { method: "PUT", body: dados })
        : api<Servico>("/servicos", { method: "POST", body: dados }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["servicos"] }),
  });
}

export function useServicosReserva(reservaId: number, habilitado = true) {
  return useQuery({
    queryKey: ["servicos-reserva", reservaId],
    queryFn: () => api<LancamentoServico[]>(`/reservas/${reservaId}/servicos`),
    enabled: habilitado,
  });
}

export function useLancarServico(reservaId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (dados: NovoLancamentoServico) =>
      api<LancamentoServico>(`/reservas/${reservaId}/servicos`, { method: "POST", body: dados }),
    onSuccess: () =>
      Promise.all([
        qc.invalidateQueries({ queryKey: ["servicos-reserva", reservaId] }),
        qc.invalidateQueries({ queryKey: ["conta-reserva", reservaId] }),
      ]),
  });
}

export function useRemoverServico(reservaId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (lancamentoId: number) =>
      api<void>(`/reservas/${reservaId}/servicos/${lancamentoId}`, { method: "DELETE" }),
    onSuccess: () =>
      Promise.all([
        qc.invalidateQueries({ queryKey: ["servicos-reserva", reservaId] }),
        qc.invalidateQueries({ queryKey: ["conta-reserva", reservaId] }),
      ]),
  });
}