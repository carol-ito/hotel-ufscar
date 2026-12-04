import { useQuery } from "@tanstack/react-query";
import { api } from "../api/apiGateway";
import type { RelatorioFaturamento, RelatorioOcupacao } from "../api/types";

export function useRelatorioOcupacao(inicio: string, fim: string, habilitado = true) {
  return useQuery({
    queryKey: ["relatorio-ocupacao", inicio, fim],
    queryFn: () => api<RelatorioOcupacao>("/relatorios/ocupacao", { params: { inicio, fim } }),
    enabled: habilitado && Boolean(inicio && fim && fim > inicio),
  });
}

export function useRelatorioFaturamento(inicio: string, fim: string, habilitado = true) {
  return useQuery({
    queryKey: ["relatorio-faturamento", inicio, fim],
    queryFn: () => api<RelatorioFaturamento>("/relatorios/faturamento", { params: { inicio, fim } }),
    enabled: habilitado && Boolean(inicio && fim && fim > inicio),
  });
}