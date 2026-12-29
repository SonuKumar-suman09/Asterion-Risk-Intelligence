import { apiRequest } from "./apiClient";
import type {
  DatasetDetail,
  DatasetInspectResponse,
  DatasetProfile,
  DatasetSummary,
  SchemaFieldSpec,
} from "@/types/dataset";

export const datasetService = {
  getSchema() {
    return apiRequest<SchemaFieldSpec[]>("/datasets/schema");
  },

  getProfiles() {
    return apiRequest<DatasetProfile[]>("/datasets/profiles");
  },

  inspect(file: File) {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest<DatasetInspectResponse>("/datasets/inspect", {
      method: "POST",
      body: formData,
    });
  },

  list() {
    return apiRequest<DatasetSummary[]>("/datasets");
  },

  getDetail(datasetId: string, offset = 0, limit = 25) {
    return apiRequest<DatasetDetail>(
      `/datasets/${datasetId}?offset=${offset}&limit=${limit}`
    );
  },

  upload(
    file: File,
    name?: string,
    options?: {
      profileId?: string;
      targetColumn?: string;
      columnMapping?: Record<string, string>;
    }
  ) {
    const formData = new FormData();
    formData.append("file", file);
    if (name?.trim()) {
      formData.append("name", name.trim());
    }
    if (options?.profileId) {
      formData.append("profile_id", options.profileId);
    }
    if (options?.targetColumn) {
      formData.append("target_column", options.targetColumn);
    }
    if (options?.columnMapping && Object.keys(options.columnMapping).length > 0) {
      formData.append("column_mapping", JSON.stringify(options.columnMapping));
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
