import { useMutation, useQueryClient } from "@tanstack/react-query";
import { datasetService } from "@/services/datasetService";
import type { DatasetSummary } from "@/types/dataset";

interface UseLoadSampleDatasetOptions {
  onSuccess?: (dataset: DatasetSummary) => void;
  onError?: (error: unknown) => void;
}

export function useLoadSampleDataset(options?: UseLoadSampleDatasetOptions) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => datasetService.loadSample(),
    onSuccess: (dataset) => {
      void queryClient.invalidateQueries({ queryKey: ["datasets"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics-overview"] });
      void queryClient.invalidateQueries({ queryKey: ["analytics-portfolio"] });
      void queryClient.invalidateQueries({ queryKey: ["alerts"] });
      options?.onSuccess?.(dataset);
    },
    onError: (error) => {
      options?.onError?.(error);
    },
  });
}
