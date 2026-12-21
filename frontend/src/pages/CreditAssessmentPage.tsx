import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ShieldCheck } from "lucide-react";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { EmptyState, LoadingState } from "@/components/ui/StateViews";
import { predictionService } from "@/services/predictionService";
import { datasetService } from "@/services/datasetService";
import { ApiError } from "@/services/apiClient";
import type { PredictionRecord, RiskCategory } from "@/types/prediction";

const applicationSchema = z.object({
  person_age: z.coerce.number().int().min(18).max(100),
  person_income: z.coerce.number().positive(),
  person_home_ownership: z.enum(["RENT", "OWN", "MORTGAGE", "OTHER"]),
  person_emp_length: z.coerce.number().min(0).max(70),
  loan_intent: z.enum([
    "EDUCATION",
    "MEDICAL",
    "VENTURE",
    "PERSONAL",
    "DEBTCONSOLIDATION",
    "HOMEIMPROVEMENT",
  ]),
  loan_grade: z.enum(["A", "B", "C", "D", "E", "F", "G"]),
  loan_amnt: z.coerce.number().positive(),
  loan_int_rate: z.coerce.number().min(0).max(100),
  loan_percent_income: z.coerce.number().min(0).max(1),
  cb_person_default_on_file: z.enum(["Y", "N"]),
  cb_person_cred_hist_length: z.coerce.number().int().min(0).max(80),
});

type ApplicationFormValues = z.infer<typeof applicationSchema>;

export function CreditAssessmentPage() {
  const queryClient = useQueryClient();
  const [latestPrediction, setLatestPrediction] =
    useState<PredictionRecord | null>(null);
  const [riskFilter, setRiskFilter] = useState<RiskCategory | "">("");
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [batchMessage, setBatchMessage] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ApplicationFormValues>({
    resolver: zodResolver(applicationSchema),
    defaultValues: {
      person_age: 30,
      person_income: 65000,
      person_home_ownership: "RENT",
      person_emp_length: 4,
      loan_intent: "PERSONAL",
      loan_grade: "B",
      loan_amnt: 12000,
      loan_int_rate: 11.2,
      loan_percent_income: 0.18,
      cb_person_default_on_file: "N",
      cb_person_cred_hist_length: 6,
    },
  });

  const datasetsQuery = useQuery({
    queryKey: ["datasets"],
    queryFn: () => datasetService.list(),
  });

  const predictionsQuery = useQuery({
    queryKey: ["predictions", riskFilter],
    queryFn: () =>
      predictionService.list({ risk_category: riskFilter, limit: 50 }),
  });

  const singleMutation = useMutation({
    mutationFn: (values: ApplicationFormValues) =>
      predictionService.predictSingle(values),
    onSuccess: (res) => {
      setFormError(null);
      setLatestPrediction(res);
      void queryClient.invalidateQueries({ queryKey: ["predictions"] });
    },
    onError: (err) => {
      setFormError(
        err instanceof ApiError ? err.message : "Prediction request failed."
      );
    },
  });

  const batchMutation = useMutation({
    mutationFn: (datasetId: string) => predictionService.predictBatch(datasetId),
    onSuccess: (res) => {
      setBatchMessage(
        `Scored ${res.processed_count} rows using ${res.model_name} (${res.model_version}): ` +
          `${res.risk_breakdown.low} low, ${res.risk_breakdown.medium} medium, ${res.risk_breakdown.high} high.`
      );
      void queryClient.invalidateQueries({ queryKey: ["predictions"] });
    },
  });

  const outcomeMutation = useMutation({
    mutationFn: ({ id, actual }: { id: string; actual: boolean }) =>
      predictionService.updateOutcome(id, actual),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["predictions"] });
    },
  });

  const inputClass =
    "mt-1 w-full rounded-lg border border-asterion-border bg-asterion-surface px-3 py-2 text-sm text-asterion-text focus:border-asterion-accent focus:outline-none";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
          Credit Assessment
        </h1>
        <p className="mt-1 text-sm text-asterion-muted">
          Score individual credit applications or batch datasets using the active calibrated ML pipeline.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <h2 className="text-base font-semibold text-asterion-text">
              Single Application Scoring
            </h2>
          </CardHeader>
          <CardContent>
            {formError && (
              <div className="mb-4 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                {formError}
              </div>
            )}

            <form
              onSubmit={handleSubmit((vals) => singleMutation.mutate(vals))}
              className="grid gap-4 sm:grid-cols-2 md:grid-cols-3"
            >
              <div>
                <label className="text-xs text-asterion-muted">Age</label>
                <input type="number" className={inputClass} {...register("person_age")} />
                {errors.person_age && (
                  <p className="mt-1 text-xs text-rose-400">{errors.person_age.message}</p>
                )}
              </div>

              <div>
                <label className="text-xs text-asterion-muted">Annual Income (₹)</label>
                <input type="number" className={inputClass} {...register("person_income")} />
              </div>

              <div>
                <label className="text-xs text-asterion-muted">Home Ownership</label>
                <select className={inputClass} {...register("person_home_ownership")}>
                  <option value="RENT">RENT</option>
                  <option value="MORTGAGE">MORTGAGE</option>
                  <option value="OWN">OWN</option>
                  <option value="OTHER">OTHER</option>
                </select>
              </div>

              <div>
                <label className="text-xs text-asterion-muted">Employment Length (yrs)</label>
                <input type="number" step="0.5" className={inputClass} {...register("person_emp_length")} />
              </div>

              <div>
                <label className="text-xs text-asterion-muted">Loan Intent</label>
                <select className={inputClass} {...register("loan_intent")}>
                  <option value="PERSONAL">PERSONAL</option>
                  <option value="EDUCATION">EDUCATION</option>
                  <option value="MEDICAL">MEDICAL</option>
                  <option value="VENTURE">VENTURE</option>
                  <option value="DEBTCONSOLIDATION">DEBTCONSOLIDATION</option>
                  <option value="HOMEIMPROVEMENT">HOMEIMPROVEMENT</option>
                </select>
              </div>

              <div>
                <label className="text-xs text-asterion-muted">Loan Grade</label>
                <select className={inputClass} {...register("loan_grade")}>
                  {["A", "B", "C", "D", "E", "F", "G"].map((g) => (
                    <option key={g} value={g}>{g}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs text-asterion-muted">Loan Amount (₹)</label>
                <input type="number" className={inputClass} {...register("loan_amnt")} />
              </div>

              <div>
                <label className="text-xs text-asterion-muted">Interest Rate (%)</label>
                <input type="number" step="0.1" className={inputClass} {...register("loan_int_rate")} />
              </div>

              <div>
                <label className="text-xs text-asterion-muted">Loan / Income Ratio</label>
                <input type="number" step="0.01" className={inputClass} {...register("loan_percent_income")} />
              </div>

              <div>
                <label className="text-xs text-asterion-muted">Prior Default on File</label>
                <select className={inputClass} {...register("cb_person_default_on_file")}>
                  <option value="N">No (N)</option>
                  <option value="Y">Yes (Y)</option>
                </select>
              </div>

              <div>
                <label className="text-xs text-asterion-muted">Credit History (yrs)</label>
                <input type="number" className={inputClass} {...register("cb_person_cred_hist_length")} />
              </div>

              <div className="flex items-end">
                <Button
                  type="submit"
                  className="w-full"
                  disabled={singleMutation.isPending}
                >
                  <ShieldCheck className="h-4 w-4" />
                  {singleMutation.isPending ? "Scoring..." : "Predict Risk"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {/* Latest Prediction Result */}
        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold text-asterion-text">
              Prediction Output
            </h2>
          </CardHeader>
          <CardContent>
            {latestPrediction ? (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs text-asterion-muted">
                    Estimated Default Probability
                  </span>
                  <Badge tone={latestPrediction.risk_category}>
                    {latestPrediction.risk_category.toUpperCase()} RISK
                  </Badge>
                </div>
                <p className="text-4xl font-bold text-asterion-text">
                  {(latestPrediction.default_probability * 100).toFixed(2)}%
                </p>
                <div className="h-2 w-full overflow-hidden rounded-full bg-asterion-bg">
                  <div
                    className={`h-full transition-all ${
                      latestPrediction.risk_category === "low"
                        ? "bg-emerald-500"
                        : latestPrediction.risk_category === "medium"
                        ? "bg-amber-500"
                        : "bg-rose-500"
                    }`}
                    style={{
                      width: `${Math.min(
                        100,
                        Math.max(2, latestPrediction.default_probability * 100)
                      )}%`,
                    }}
                  />
                </div>
                <div className="space-y-1 border-t border-asterion-border pt-3 text-xs text-asterion-muted">
                  <p>
                    Model:{" "}
                    <span className="font-mono text-asterion-text">
                      {latestPrediction.model_name} ({latestPrediction.model_version})
                    </span>
                  </p>
                  <p>
                    Timestamp:{" "}
                    {new Date(latestPrediction.created_at).toLocaleString()}
                  </p>
                </div>
                <p className="rounded-lg border border-asterion-border bg-asterion-bg p-2.5 text-[11px] text-asterion-muted">
                  {latestPrediction.estimate_disclaimer}
                </p>
              </div>
            ) : (
              <p className="text-sm text-asterion-muted">
                Submit an application to compute a calibrated default probability from the active ML model.
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Batch Dataset Scoring */}
      <Card>
        <CardHeader>
          <h2 className="text-base font-semibold text-asterion-text">
            Batch Dataset Scoring
          </h2>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={selectedDatasetId}
              onChange={(e) => setSelectedDatasetId(e.target.value)}
              className="min-w-[240px] rounded-lg border border-asterion-border bg-asterion-surface px-3 py-2 text-sm text-asterion-text"
            >
              <option value="">Select an uploaded dataset...</option>
              {datasetsQuery.data?.map((ds) => (
                <option key={ds.id} value={ds.id}>
                  {ds.name} ({ds.row_count} rows)
                </option>
              ))}
            </select>
            <Button
              variant="secondary"
              disabled={!selectedDatasetId || batchMutation.isPending}
              onClick={() => batchMutation.mutate(selectedDatasetId)}
            >
              {batchMutation.isPending ? "Scoring Batch..." : "Run Batch Scoring"}
            </Button>
          </div>
          {batchMessage && (
            <p className="mt-3 text-xs text-teal-300">{batchMessage}</p>
          )}
        </CardContent>
      </Card>

      {/* Prediction History */}
      <Card>
        <CardHeader className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-asterion-text">
            Prediction History
          </h2>
          <select
            value={riskFilter}
            onChange={(e) =>
              setRiskFilter(e.target.value as RiskCategory | "")
            }
            className="rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
          >
            <option value="">All Risk Tiers</option>
            <option value="low">Low Risk</option>
            <option value="medium">Medium Risk</option>
            <option value="high">High Risk</option>
          </select>
        </CardHeader>
        <CardContent>
          {predictionsQuery.isLoading ? (
            <LoadingState label="Loading predictions..." />
          ) : !predictionsQuery.data?.length ? (
            <EmptyState
              title="No predictions recorded yet"
              description="Run a single application score or batch dataset scoring above to populate prediction history."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-asterion-border text-asterion-muted">
                    <th className="pb-2 font-medium">Date</th>
                    <th className="pb-2 font-medium">Loan Amount</th>
                    <th className="pb-2 font-medium">Income</th>
                    <th className="pb-2 font-medium">Grade</th>
                    <th className="pb-2 font-medium">Est. Prob</th>
                    <th className="pb-2 font-medium">Tier</th>
                    <th className="pb-2 font-medium">Verified Outcome</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-asterion-border">
                  {predictionsQuery.data.map((p) => (
                    <tr key={p.id}>
                      <td className="py-2.5 text-asterion-muted">
                        {new Date(p.created_at).toLocaleDateString()}
                      </td>
                      <td className="py-2.5 text-asterion-text">
                        ₹{Number(p.input_features.loan_amnt).toLocaleString("en-IN")}
                      </td>
                      <td className="py-2.5 text-asterion-text">
                        ₹{Number(p.input_features.person_income).toLocaleString("en-IN")}
                      </td>
                      <td className="py-2.5 font-mono text-asterion-text">
                        {p.input_features.loan_grade}
                      </td>
                      <td className="py-2.5 font-mono text-asterion-text">
                        {(p.default_probability * 100).toFixed(2)}%
                      </td>
                      <td className="py-2.5">
                        <Badge tone={p.risk_category}>
                          {p.risk_category.toUpperCase()}
                        </Badge>
                      </td>
                      <td className="py-2.5">
                        {p.actual_default === null ? (
                          <div className="flex gap-1.5">
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() =>
                                outcomeMutation.mutate({
                                  id: p.id,
                                  actual: false,
                                })
                              }
                            >
                              Paid
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() =>
                                outcomeMutation.mutate({
                                  id: p.id,
                                  actual: true,
                                })
                              }
                            >
                              Defaulted
                            </Button>
                          </div>
                        ) : (
                          <Badge tone={p.actual_default ? "high" : "low"}>
                            {p.actual_default ? "Default" : "Non-Default"}
                          </Badge>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
