import { apiRequest } from "./apiClient";
import type {
  DatasetDetail,
  DatasetSummary,
  SchemaFieldSpec,
} from "@/types/dataset";

export const datasetService = {
  getSchema() {
    return apiRequest<SchemaFieldSpec[]>("/datasets/schema");
  },

  list() {
    return apiRequest<DatasetSummary[]>("/datasets");
  },

  getDetail(datasetId: string, offset = 0, limit = 25) {
    return apiRequest<DatasetDetail>(
      `/datasets/${datasetId}?offset=${offset}&limit=${limit}`
    );
  },

  upload(file: File, name?: string) {
    const formData = new FormData();
    formData.append("file", file);
    if (name?.trim()) {
      formData.append("name", name.trim());
    }
    return apiRequest<DatasetSummary>("/datasets/upload", {
      method: "POST",
      body: formData,
    });
  },

  remove(datasetId: string) {
    return apiRequest<void>(`/datasets/${datasetId}`, {
      method: "DELETE",
    });
  },

  loadSample() {
    return apiRequest<DatasetSummary>("/datasets/sample", {
      method: "POST",
    });
  },
};
