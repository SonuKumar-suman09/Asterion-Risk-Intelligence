import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { SlidersHorizontal } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { ChartTooltip } from "@/components/ui/ChartTooltip";
import { EmptyState, LoadingState } from "@/components/ui/StateViews";
import { scenarioService } from "@/services/scenarioService";
import { ApiError } from "@/services/apiClient";
import type { CreditApplicationInput } from "@/types/prediction";
import type { ScenarioRecord } from "@/types/scenario";

const DEFAULT_APPLICATION: CreditApplicationInput = {
  person_age: 30,
  person_income: 55000,
  person_home_ownership: "RENT",
  person_emp_length: 3,
  loan_intent: "PERSONAL",
  loan_grade: "C",
  loan_amnt: 15000,
  loan_int_rate: 14.2,
  loan_percent_income: 0.27,
  cb_person_default_on_file: "N",
  cb_person_cred_hist_length: 5,
};

export function ScenarioSimulatorPage() {
  const queryClient = useQueryClient();
  const [scenarioName, setScenarioName] = useState("Lower Loan & Higher Income");
  const [baseline, setBaseline] = useState<CreditApplicationInput>({
    ...DEFAULT_APPLICATION,
  });
  const [modified, setModified] = useState<CreditApplicationInput>({
    ...DEFAULT_APPLICATION,
    person_income: 75000,
    loan_amnt: 10000,
    loan_int_rate: 10.5,
    loan_percent_income: 0.13,
  });
  const [latestResult, setLatestResult] = useState<ScenarioRecord | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const historyQuery = useQuery({
    queryKey: ["scenarios"],
    queryFn: () => scenarioService.list(),
  });

  const simulateMutation = useMutation({
    mutationFn: () =>
      scenarioService.simulate({
        name: scenarioName,
        baseline_features: baseline,
        modified_features: modified,
      }),
    onSuccess: (res) => {
      setErrorMsg(null);
      setLatestResult(res);
      void queryClient.invalidateQueries({ queryKey: ["scenarios"] });
    },
    onError: (err) => {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Simulation failed."
      );
    },
  });

  const inputClass =
    "mt-1 w-full rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text focus:border-asterion-accent focus:outline-none";

  const chartData = latestResult
    ? [
        {
          name: "Baseline",
          probability: Number(
            (latestResult.baseline_probability * 100).toFixed(2)
          ),
          fill: "#38BDF8",
        },
        {
          name: "Modified",
          probability: Number(
            (latestResult.modified_probability * 100).toFixed(2)
          ),
          fill: latestResult.probability_delta <= 0 ? "#10B981" : "#F43F5E",
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
          What-If Scenario Simulator
        </h1>
        <p className="mt-1 text-sm text-asterion-muted">
          Test alternative financial scenarios using the exact active ML pipeline and compare predicted default probabilities.
        </p>
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-semibold text-asterion-text">
              Configure Baseline vs. Modified Scenario
            </h2>
            <input
              type="text"
              value={scenarioName}
              onChange={(e) => setScenarioName(e.target.value)}
              placeholder="Scenario name"
              className="w-64 rounded-lg border border-asterion-border bg-asterion-surface px-3 py-1.5 text-xs text-asterion-text"
            />
          </div>
        </CardHeader>
        <CardContent>
          {errorMsg && (
            <div className="mb-4 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
              {errorMsg}
            </div>
          )}

          <div className="grid gap-6 lg:grid-cols-2">
            {/* Baseline */}
            <div className="space-y-3 rounded-lg border border-asterion-border bg-asterion-bg/50 p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-asterion-blue">
                Baseline Scenario
              </h3>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="text-[11px] text-asterion-muted">Annual Income (₹)</label>
                  <input
                    type="number"
                    className={inputClass}
                    value={baseline.person_income}
                    onChange={(e) =>
                      setBaseline({ ...baseline, person_income: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="text-[11px] text-asterion-muted">Loan Amount (₹)</label>
                  <input
                    type="number"
                    className={inputClass}
                    value={baseline.loan_amnt}
                    onChange={(e) =>
                      setBaseline({ ...baseline, loan_amnt: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="text-[11px] text-asterion-muted">Interest Rate (%)</label>
                  <input
                    type="number"
                    step="0.1"
                    className={inputClass}
                    value={baseline.loan_int_rate}
                    onChange={(e) =>
                      setBaseline({ ...baseline, loan_int_rate: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="text-[11px] text-asterion-muted">Employment Length (yrs)</label>
                  <input
                    type="number"
                    step="0.5"
                    className={inputClass}
                    value={baseline.person_emp_length}
                    onChange={(e) =>
                      setBaseline({ ...baseline, person_emp_length: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="text-[11px] text-asterion-muted">Loan / Income Ratio</label>
                  <input
                    type="number"
                    step="0.01"
                    className={inputClass}
                    value={baseline.loan_percent_income}
                    onChange={(e) =>
                      setBaseline({ ...baseline, loan_percent_income: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="text-[11px] text-asterion-muted">Loan Grade</label>
                  <select
                    className={inputClass}
                    value={baseline.loan_grade}
                    onChange={(e) =>
                      setBaseline({
                        ...baseline,
                        loan_grade: e.target.value as CreditApplicationInput["loan_grade"],
                      })
                    }
                  >
                    {["A", "B", "C", "D", "E", "F", "G"].map((g) => (
                      <option key={g} value={g}>{g}</option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            {/* Modified */}
            <div className="space-y-3 rounded-lg border border-asterion-accent/30 bg-asterion-bg/50 p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-asterion-accent">
                Modified Scenario
              </h3>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="text-[11px] text-asterion-muted">Annual Income (₹)</label>
                  <input
                    type="number"
                    className={inputClass}
                    value={modified.person_income}
                    onChange={(e) =>
                      setModified({ ...modified, person_income: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="text-[11px] text-asterion-muted">Loan Amount (₹)</label>
                  <input
                    type="number"
                    className={inputClass}
                    value={modified.loan_amnt}
                    onChange={(e) =>
                      setModified({ ...modified, loan_amnt: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="text-[11px] text-asterion-muted">Interest Rate (%)</label>
                  <input
                    type="number"
                    step="0.1"
                    className={inputClass}
                    value={modified.loan_int_rate}
                    onChange={(e) =>
                      setModified({ ...modified, loan_int_rate: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="text-[11px] text-asterion-muted">Employment Length (yrs)</label>
                  <input
                    type="number"
                    step="0.5"
                    className={inputClass}
                    value={modified.person_emp_length}
                    onChange={(e) =>
                      setModified({ ...modified, person_emp_length: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="text-[11px] text-asterion-muted">Loan / Income Ratio</label>
                  <input
                    type="number"
                    step="0.01"
                    className={inputClass}
                    value={modified.loan_percent_income}
                    onChange={(e) =>
                      setModified({ ...modified, loan_percent_income: Number(e.target.value) })
                    }
                  />
                </div>
                <div>
                  <label className="text-[11px] text-asterion-muted">Loan Grade</label>
                  <select
                    className={inputClass}
                    value={modified.loan_grade}
                    onChange={(e) =>
                      setModified({
                        ...modified,
                        loan_grade: e.target.value as CreditApplicationInput["loan_grade"],
                      })
                    }
                  >
                    {["A", "B", "C", "D", "E", "F", "G"].map((g) => (
                      <option key={g} value={g}>{g}</option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
          </div>

          <div className="mt-5 flex justify-end">
            <Button
              onClick={() => simulateMutation.mutate()}
              disabled={simulateMutation.isPending}
            >
              <SlidersHorizontal className="h-4 w-4" />
              {simulateMutation.isPending ? "Simulating..." : "Run & Save Simulation"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {latestResult && (
        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold text-asterion-text">
              Simulation Comparison: {latestResult.name}
            </h2>
          </CardHeader>
          <CardContent className="grid gap-6 lg:grid-cols-2">
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-3">
                <div className="rounded-lg border border-asterion-border bg-asterion-bg p-3">
                  <p className="text-[11px] text-asterion-muted">Baseline</p>
                  <p className="mt-1 text-xl font-bold text-asterion-blue">
                    {(latestResult.baseline_probability * 100).toFixed(2)}%
                  </p>
                  <Badge tone={latestResult.baseline_risk_category} className="mt-1">
                    {latestResult.baseline_risk_category.toUpperCase()}
                  </Badge>
                </div>
                <div className="rounded-lg border border-asterion-border bg-asterion-bg p-3">
                  <p className="text-[11px] text-asterion-muted">Modified</p>
                  <p className="mt-1 text-xl font-bold text-asterion-text">
                    {(latestResult.modified_probability * 100).toFixed(2)}%
                  </p>
                  <Badge tone={latestResult.modified_risk_category} className="mt-1">
                    {latestResult.modified_risk_category.toUpperCase()}
                  </Badge>
                </div>
                <div className="rounded-lg border border-asterion-border bg-asterion-bg p-3">
                  <p className="text-[11px] text-asterion-muted">Delta</p>
                  <p
                    className={`mt-1 text-xl font-bold ${
                      latestResult.probability_delta <= 0
                        ? "text-emerald-400"
                        : "text-rose-400"
                    }`}
                  >
                    {latestResult.probability_delta >= 0 ? "+" : ""}
                    {(latestResult.probability_delta * 100).toFixed(2)}%
                  </p>
                </div>
              </div>
              <p className="rounded-lg border border-asterion-border bg-asterion-bg p-3 text-[11px] text-asterion-muted">
                {latestResult.disclaimer}
              </p>
            </div>

            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="name" stroke="#94A3B8" fontSize={11} />
                  <YAxis stroke="#94A3B8" fontSize={11} unit="%" />
                  <Tooltip
                    content={<ChartTooltip />}
                    wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
                    allowEscapeViewBox={{ x: false, y: false }}
                  />
                  <Bar dataKey="probability" radius={[4, 4, 0, 0]}>
                    {chartData.map((d) => (
                      <Cell key={d.name} fill={d.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Saved Scenarios */}
      <Card>
        <CardHeader>
          <h2 className="text-base font-semibold text-asterion-text">
            Saved Scenario History
          </h2>
        </CardHeader>
        <CardContent>
          {historyQuery.isLoading ? (
            <LoadingState label="Loading saved scenarios..." />
          ) : !historyQuery.data?.length ? (
            <EmptyState
              title="No scenarios saved yet"
              description="Configure baseline and modified inputs above and run a simulation to save scenarios."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-asterion-border text-asterion-muted">
                    <th className="pb-2 font-medium">Scenario</th>
                    <th className="pb-2 font-medium">Baseline</th>
                    <th className="pb-2 font-medium">Modified</th>
                    <th className="pb-2 font-medium">Delta</th>
                    <th className="pb-2 font-medium">Model</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-asterion-border">
                  {historyQuery.data.map((s) => (
                    <tr key={s.id}>
                      <td className="py-2.5 font-medium text-asterion-text">
                        {s.name}
                      </td>
                      <td className="py-2.5 font-mono text-asterion-muted">
                        {(s.baseline_probability * 100).toFixed(2)}%
                      </td>
                      <td className="py-2.5 font-mono text-asterion-text">
                        {(s.modified_probability * 100).toFixed(2)}%
                      </td>
                      <td
                        className={`py-2.5 font-mono ${
                          s.probability_delta <= 0
                            ? "text-emerald-400"
                            : "text-rose-400"
                        }`}
                      >
                        {s.probability_delta >= 0 ? "+" : ""}
                        {(s.probability_delta * 100).toFixed(2)}%
                      </td>
                      <td className="py-2.5 font-mono text-asterion-muted">
                        {s.model_name} ({s.model_version})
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
