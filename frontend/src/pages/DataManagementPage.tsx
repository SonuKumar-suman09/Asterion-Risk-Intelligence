import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Database, FileSpreadsheet, Loader2, Trash2, UploadCloud } from "lucide-react";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/StateViews";
import { datasetService } from "@/services/datasetService";
import { ApiError } from "@/services/apiClient";
import { useLoadSampleDataset } from "@/hooks/useLoadSampleDataset";
import type { DatasetInspectResponse } from "@/types/dataset";

export function DataManagementPage() {
  const queryClient = useQueryClient();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [datasetName, setDatasetName] = useState("");
  const [selectedDatasetId, setSelectedDatasetId] = useState<string | null>(
    null
  );
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const [showSchema, setShowSchema] = useState(false);
  const [inspection, setInspection] = useState<DatasetInspectResponse | null>(null);
  const [selectedProfileId, setSelectedProfileId] = useState<string>("credit_risk_v1");
  const [selectedTargetColumn, setSelectedTargetColumn] = useState<string>("");
  const [columnMapping, setColumnMapping] = useState<Record<string, string>>({});

  const datasetsQuery = useQuery({
    queryKey: ["datasets"],
    queryFn: () => datasetService.list(),
  });

  const profilesQuery = useQuery({
    queryKey: ["dataset-profiles"],
    queryFn: () => datasetService.getProfiles(),
  });

  const schemaQuery = useQuery({
    queryKey: ["dataset-schema"],
    queryFn: () => datasetService.getSchema(),
    enabled: showSchema,
  });

  const activeId = selectedDatasetId ?? datasetsQuery.data?.[0]?.id ?? null;

  const detailQuery = useQuery({
    queryKey: ["dataset-detail", activeId],
    queryFn: () => datasetService.getDetail(activeId!, 0, 20),
    enabled: Boolean(activeId),
  });

  const inspectMutation = useMutation({
    mutationFn: () => {
      if (!selectedFile) throw new Error("Select a CSV file first.");
      return datasetService.inspect(selectedFile);
    },
    onSuccess: (res) => {
      setUploadError(null);
      setInspection(res);
      setSelectedProfileId(res.detected_profile_id);
      setSelectedTargetColumn(res.suggested_target_column ?? "");
      setColumnMapping(res.suggested_mapping ?? {});
    },
    onError: (err) => {
      setInspection(null);
      setUploadError(
        err instanceof ApiError ? err.message : "Failed to inspect CSV schema."
      );
    },
  });

  const uploadMutation = useMutation({
    mutationFn: () => {
      if (!selectedFile) throw new Error("Select a CSV file first.");
      return datasetService.upload(
        selectedFile,
        datasetName,
        inspection
          ? {
              profileId: selectedProfileId,
              targetColumn: selectedTargetColumn || undefined,
              columnMapping,
            }
          : undefined
      );
    },
    onSuccess: (created) => {
      setUploadError(null);
      setUploadSuccess(`Uploaded "${created.name}" (${created.row_count} rows).`);
      setSelectedFile(null);
      setDatasetName("");
      setInspection(null);
      setSelectedDatasetId(created.id);
      void queryClient.invalidateQueries({ queryKey: ["datasets"] });
    },
    onError: (err) => {
      setUploadSuccess(null);
      setUploadError(
        err instanceof ApiError ? err.message : "Failed to upload CSV."
      );
    },
  });

  const sampleMutation = useLoadSampleDataset({
    onSuccess: (created) => {
      setUploadError(null);
      setUploadSuccess(
        `Sample Dataset Loaded Successfully — "${created.name}" (${created.row_count} rows).`
      );
      setSelectedDatasetId(created.id);
    },
    onError: (err) => {
      setUploadSuccess(null);
      setUploadError(
        err instanceof ApiError ? err.message : "Failed to load sample dataset."
      );
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => datasetService.remove(id),
    onSuccess: (_data, deletedId) => {
      if (selectedDatasetId === deletedId) {
        setSelectedDatasetId(null);
      }
      void queryClient.invalidateQueries({ queryKey: ["datasets"] });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
            Data Management
          </h1>
          <p className="mt-1 text-sm text-asterion-muted">
            Upload credit risk CSV files, inspect schema mapping, and review automated data quality reports.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            size="sm"
            onClick={() => sampleMutation.mutate()}
            disabled={sampleMutation.isPending}
          >
            {sampleMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Database className="h-4 w-4" />
            )}
            {sampleMutation.isPending
              ? "Loading Sample Dataset..."
              : sampleMutation.isSuccess
                ? "Sample Dataset Loaded Successfully"
                : "Load Sample Dataset"}
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => setShowSchema((prev) => !prev)}
          >
            {showSchema ? "Hide Schema Mapping" : "View Credit Risk Schema"}
          </Button>
        </div>
      </div>

      {showSchema && (
        <Card>
          <CardHeader>
            <h2 className="text-sm font-semibold text-asterion-text">
              Documented Credit Risk Schema (credit_risk_v1)
            </h2>
          </CardHeader>
          <CardContent>
            {schemaQuery.isLoading ? (
              <LoadingState label="Loading schema..." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-asterion-border text-asterion-muted">
                      <th className="pb-2 font-medium">Column</th>
                      <th className="pb-2 font-medium">Type</th>
                      <th className="pb-2 font-medium">Required</th>
                      <th className="pb-2 font-medium">Constraints</th>
                      <th className="pb-2 font-medium">Description</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-asterion-border">
                    {schemaQuery.data?.map((field) => (
                      <tr key={field.name}>
                        <td className="py-2 font-mono text-asterion-accent">
                          {field.name}
                        </td>
                        <td className="py-2 text-asterion-muted">{field.dtype}</td>
                        <td className="py-2">
                          <Badge tone={field.required ? "teal" : "neutral"}>
                            {field.required ? "Required" : "Optional"}
                          </Badge>
                        </td>
                        <td className="py-2 text-asterion-muted">
                          {field.constraints}
                        </td>
                        <td className="py-2 text-asterion-text">
                          {field.description}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Upload Form */}
      <Card>
        <CardHeader>
          <h2 className="text-base font-semibold text-asterion-text">
            Upload CSV Dataset
          </h2>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              uploadMutation.mutate();
            }}
            className="grid gap-4 md:grid-cols-3 md:items-end"
          >
            <div>
              <label
                htmlFor="dataset-name"
                className="block text-xs font-medium text-asterion-muted"
              >
                Dataset Name (optional)
              </label>
              <input
                id="dataset-name"
                type="text"
                value={datasetName}
                onChange={(e) => setDatasetName(e.target.value)}
                placeholder="e.g. Kaggle Credit Risk Q4"
                className="mt-1.5 w-full rounded-lg border border-asterion-border bg-asterion-surface px-3 py-2 text-sm text-asterion-text focus:border-asterion-accent focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="csv-file"
                className="block text-xs font-medium text-asterion-muted"
              >
                CSV File (max 25 MB)
              </label>
              <input
                id="csv-file"
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => {
                  setSelectedFile(e.target.files?.[0] ?? null);
                  setInspection(null);
                }}
                className="mt-1.5 block w-full text-xs text-asterion-muted file:mr-3 file:rounded-lg file:border file:border-asterion-border file:bg-asterion-surface file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-asterion-text hover:file:bg-slate-800"
              />
            </div>

            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="secondary"
                disabled={!selectedFile || inspectMutation.isPending}
                onClick={() => inspectMutation.mutate()}
              >
                {inspectMutation.isPending ? "Inspecting..." : "Inspect & Map Schema"}
              </Button>
              <Button
                type="submit"
                disabled={!selectedFile || uploadMutation.isPending}
              >
                <UploadCloud className="h-4 w-4" />
                {uploadMutation.isPending
                  ? "Validating..."
                  : inspection
                    ? "Confirm Mapping & Upload"
                    : "Upload & Analyze"}
              </Button>
            </div>
          </form>

          {inspection && (
            <div className="mt-5 space-y-4 rounded-xl border border-asterion-border bg-asterion-surface/60 p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-sm font-semibold text-asterion-text">
                    Schema Onboarding — {inspection.row_count.toLocaleString()} rows, {inspection.column_count} columns
                  </h3>
                  <p className="text-xs text-asterion-muted">
                    Detected profile: <span className="text-asterion-accent">{inspection.detected_profile_name}</span> ({(inspection.match_ratio * 100).toFixed(0)}% match) · Duplicates: {inspection.duplicate_count}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-3">
                  <div>
                    <label className="block text-[11px] text-asterion-muted">Dataset Profile</label>
                    <select
                      value={selectedProfileId}
                      onChange={(e) => setSelectedProfileId(e.target.value)}
                      className="mt-1 rounded-lg border border-asterion-border bg-asterion-card px-2.5 py-1.5 text-xs text-asterion-text"
                    >
                      {(profilesQuery.data ?? []).map((p) => (
                        <option key={p.profile_id} value={p.profile_id}>
                          {p.display_name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] text-asterion-muted">Target Column</label>
                    <select
                      value={selectedTargetColumn}
                      onChange={(e) => setSelectedTargetColumn(e.target.value)}
                      className="mt-1 rounded-lg border border-asterion-border bg-asterion-card px-2.5 py-1.5 text-xs text-asterion-text"
                    >
                      <option value="">None / Unlabelled</option>
                      {inspection.columns.map((c) => (
                        <option key={c.incoming_column} value={c.incoming_column}>
                          {c.incoming_column}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>

              {inspection.leakage_warnings.length > 0 && (
                <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
                  <strong>Potential Leakage Columns Detected:</strong>{" "}
                  {inspection.leakage_warnings.join(", ")} (excluded automatically during supervised training).
                </div>
              )}

              <div className="max-h-56 overflow-y-auto overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-asterion-border text-asterion-muted">
                      <th className="pb-2 font-medium">Incoming Column</th>
                      <th className="pb-2 font-medium">Detected Type</th>
                      <th className="pb-2 font-medium">Missing</th>
                      <th className="pb-2 font-medium">Unique</th>
                      <th className="pb-2 font-medium">Suggested / Confirmed Mapping</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-asterion-border">
                    {inspection.columns.map((col) => {
                      const mappedCanonical =
                        Object.entries(columnMapping).find(
                          ([, raw]) => raw === col.incoming_column
                        )?.[0] ?? "";
                      return (
                        <tr key={col.incoming_column}>
                          <td className="py-1.5 font-mono text-asterion-text">
                            {col.incoming_column}
                            {col.is_potential_leakage && (
                              <span className="ml-2 rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] text-amber-300">
                                leakage risk
                              </span>
                            )}
                          </td>
                          <td className="py-1.5 text-asterion-muted">{col.inferred_dtype}</td>
                          <td className="py-1.5 text-asterion-muted">{col.missing_count}</td>
                          <td className="py-1.5 text-asterion-muted">{col.unique_count}</td>
                          <td className="py-1.5">
                            <input
                              type="text"
                              value={mappedCanonical}
                              placeholder="canonical field (optional)"
                              onChange={(e) => {
                                const nextCanonical = e.target.value.trim();
                                setColumnMapping((prev) => {
                                  const copy = { ...prev };
                                  for (const [k, v] of Object.entries(copy)) {
                                    if (v === col.incoming_column) delete copy[k];
                                  }
                                  if (nextCanonical) {
                                    copy[nextCanonical] = col.incoming_column;
                                  }
                                  return copy;
                                });
                              }}
                              className="w-48 rounded border border-asterion-border bg-asterion-card px-2 py-1 font-mono text-xs text-asterion-text"
                            />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {uploadError && (
            <div className="mt-4 flex items-start gap-3 rounded-lg border border-rose-500/30 bg-rose-500/10 p-3.5 text-xs text-rose-200">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
              <div className="flex-1 space-y-1">
                <p className="font-semibold text-rose-300">
                  {uploadError.includes("Invalid Dataset Format") ||
                  uploadError.includes("schema")
                    ? "Invalid Dataset Format"
                    : "Dataset Upload Failed"}
                </p>
                <p className="leading-relaxed text-rose-200/90">
                  {uploadError.replace(/^Invalid Dataset Format:\s*/i, "")}
                </p>
                {!showSchema && (
                  <button
                    type="button"
                    onClick={() => setShowSchema(true)}
                    className="pt-1 font-medium text-asterion-accent hover:underline"
                  >
                    Inspect Required Credit Risk Schema
                  </button>
                )}
              </div>
            </div>
          )}
          {uploadSuccess && (
            <div className="mt-4 rounded-lg border border-teal-500/30 bg-teal-500/10 px-3 py-2 text-xs text-teal-200">
              {uploadSuccess}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Dataset History */}
      {datasetsQuery.isLoading ? (
        <LoadingState label="Loading uploaded datasets..." />
      ) : datasetsQuery.isError ? (
        <ErrorState
          message="Could not fetch datasets from the backend."
          onRetry={() => void datasetsQuery.refetch()}
        />
      ) : !datasetsQuery.data?.length ? (
        <EmptyState
          title="No datasets uploaded yet"
          description="Load the bundled 120-row credit-risk sample dataset or upload your own CSV file above to generate a data quality report."
          action={
            <Button
              size="sm"
              onClick={() => sampleMutation.mutate()}
              disabled={sampleMutation.isPending}
            >
              {sampleMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Database className="h-4 w-4" />
              )}
              {sampleMutation.isPending
                ? "Loading Sample Dataset..."
                : "Load Sample Dataset"}
            </Button>
          }
        />
      ) : (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <h2 className="text-base font-semibold text-asterion-text">
                Upload History ({datasetsQuery.data.length})
              </h2>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-asterion-border text-xs text-asterion-muted">
                      <th className="pb-2 font-medium">Dataset</th>
                      <th className="pb-2 font-medium">Rows</th>
                      <th className="pb-2 font-medium">Missing %</th>
                      <th className="pb-2 font-medium">Duplicates</th>
                      <th className="pb-2 font-medium">Invalid</th>
                      <th className="pb-2 font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-asterion-border">
                    {datasetsQuery.data.map((ds) => (
                      <tr
                        key={ds.id}
                        className={
                          activeId === ds.id ? "bg-asterion-accent/5" : ""
                        }
                      >
                        <td className="py-3">
                          <button
                            type="button"
                            onClick={() => setSelectedDatasetId(ds.id)}
                            className="flex items-center gap-2 text-left font-medium text-asterion-text hover:text-asterion-accent"
                          >
                            <FileSpreadsheet className="h-4 w-4 text-asterion-accent" />
                            <span>{ds.name}</span>
                          </button>
                        </td>
                        <td className="py-3 text-asterion-muted">
                          {ds.row_count.toLocaleString()}
                        </td>
                        <td className="py-3 text-asterion-muted">
                          {ds.missing_pct}%
                        </td>
                        <td className="py-3 text-asterion-muted">
                          {ds.duplicate_count}
                        </td>
                        <td className="py-3">
                          <Badge tone={ds.invalid_count > 0 ? "medium" : "low"}>
                            {ds.invalid_count}
                          </Badge>
                        </td>
                        <td className="py-3">
                          <Button
                            variant="ghost"
                            size="sm"
                            aria-label={`Delete ${ds.name}`}
                            onClick={() => {
                              if (
                                window.confirm(
                                  `Delete dataset "${ds.name}"? This cannot be undone.`
                                )
                              ) {
                                deleteMutation.mutate(ds.id);
                              }
                            }}
                          >
                            <Trash2 className="h-4 w-4 text-rose-400" />
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>

          {/* Quality Report, Columns & Preview */}
          {detailQuery.data && (
            <div className="space-y-6">
              <div className="grid gap-4 sm:grid-cols-4">
                <Card>
                  <CardContent>
                    <p className="text-xs text-asterion-muted">Total Rows</p>
                    <p className="mt-1 text-2xl font-bold text-asterion-text">
                      {detailQuery.data.row_count.toLocaleString()}
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent>
                    <p className="text-xs text-asterion-muted">Missing Cells</p>
                    <p className="mt-1 text-2xl font-bold text-asterion-text">
                      {detailQuery.data.missing_pct}%
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent>
                    <p className="text-xs text-asterion-muted">
                      Duplicate Rows
                    </p>
                    <p className="mt-1 text-2xl font-bold text-asterion-text">
                      {detailQuery.data.duplicate_count}
                    </p>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent>
                    <p className="text-xs text-asterion-muted">
                      Invalid Records
                    </p>
                    <p className="mt-1 text-2xl font-bold text-asterion-text">
                      {detailQuery.data.invalid_count}
                    </p>
                  </CardContent>
                </Card>
              </div>

              <Card>
                <CardHeader>
                  <h3 className="text-sm font-semibold text-asterion-text">
                    Column Profiles ({detailQuery.data.columns.length})
                  </h3>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-asterion-border text-asterion-muted">
                          <th className="pb-2 font-medium">Column</th>
                          <th className="pb-2 font-medium">Dtype</th>
                          <th className="pb-2 font-medium">Missing</th>
                          <th className="pb-2 font-medium">Unique</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-asterion-border">
                        {detailQuery.data.columns.map((col) => (
                          <tr key={col.id}>
                            <td className="py-2 font-mono text-asterion-accent">
                              {col.column_name}
                            </td>
                            <td className="py-2 text-asterion-muted">
                              {col.inferred_dtype}
                            </td>
                            <td className="py-2 text-asterion-text">
                              {col.missing_count}
                            </td>
                            <td className="py-2 text-asterion-text">
                              {col.unique_count}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <h3 className="text-sm font-semibold text-asterion-text">
                    Record Preview (first {detailQuery.data.preview_rows.length}{" "}
                    of {detailQuery.data.total_preview_rows})
                  </h3>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-asterion-border text-asterion-muted">
                          {detailQuery.data.columns.map((col) => (
                            <th key={col.id} className="pb-2 pr-4 font-medium">
                              {col.column_name}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-asterion-border">
                        {detailQuery.data.preview_rows.map((row, idx) => (
                          <tr key={idx}>
                            {detailQuery.data!.columns.map((col) => (
                              <td
                                key={col.id}
                                className="py-2 pr-4 text-asterion-text whitespace-nowrap"
                              >
                                {row[col.column_name] === null ||
                                row[col.column_name] === undefined
                                  ? "—"
                                  : String(row[col.column_name])}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </CardContent>
              </Card>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
