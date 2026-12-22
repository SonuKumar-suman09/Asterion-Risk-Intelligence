import type { TooltipProps } from "recharts";

interface CustomTooltipPayloadItem {
  name?: string | number;
  value?: string | number;
  color?: string;
  payload?: Record<string, unknown>;
}

interface ChartTooltipProps extends TooltipProps<number, string> {
  labelPrefix?: string;
  valueFormatter?: (
    value: number | string,
    name: string,
    payload?: Record<string, unknown>
  ) => string;
}

export function ChartTooltip({
  active,
  payload,
  label,
  labelPrefix,
  valueFormatter,
}: ChartTooltipProps) {
  if (!active || !payload || payload.length === 0) {
    return null;
  }

  const items = payload as unknown as CustomTooltipPayloadItem[];

  return (
    <div className="pointer-events-none z-50 min-w-[160px] rounded-lg border border-slate-600 bg-slate-800 px-3 py-2 text-xs text-slate-50 shadow-xl">
      {label !== undefined && label !== null && String(label) !== "" && (
        <p className="mb-1.5 border-b border-slate-700 pb-1 font-semibold text-slate-100">
          {labelPrefix ? `${labelPrefix}: ` : ""}
          {String(label)}
        </p>
      )}
      <div className="space-y-1">
        {items.map((item, idx) => {
          const rawName = String(item.name ?? "Value");
          const rawVal = item.value ?? "—";
          const formattedVal = valueFormatter
            ? valueFormatter(rawVal, rawName, item.payload)
            : typeof rawVal === "number"
              ? rawVal.toLocaleString()
              : String(rawVal);

          return (
            <div
              key={`${rawName}-${idx}`}
              className="flex items-center justify-between gap-4"
            >
              <span className="flex items-center gap-1.5 text-slate-300">
                {item.color && (
                  <span
                    className="inline-block h-2 w-2 rounded-full"
                    style={{ backgroundColor: item.color }}
                  />
                )}
                {rawName}
              </span>
              <span className="font-mono font-semibold text-slate-50">
                {formattedVal}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function RiskDonutTooltip({
  active,
  payload,
}: TooltipProps<number, string>) {
  if (!active || !payload || payload.length === 0) {
    return null;
  }
  const item = payload[0] as unknown as CustomTooltipPayloadItem;
  const row = item.payload ?? {};
  const category = String(row.category ?? item.name ?? "").toUpperCase();
  const count = Number(row.count ?? item.value ?? 0);
  const percentage = Number(row.percentage ?? 0);

  return (
    <div className="pointer-events-none z-50 min-w-[180px] rounded-lg border border-slate-600 bg-slate-800 px-3 py-2.5 text-xs text-slate-50 shadow-xl">
      <div className="mb-1.5 flex items-center gap-2 border-b border-slate-700 pb-1 font-semibold text-slate-100">
        {item.color && (
          <span
            className="inline-block h-2.5 w-2.5 rounded-full"
            style={{ backgroundColor: item.color }}
          />
        )}
        <span>Risk Category: {category}</span>
      </div>
      <div className="space-y-1">
        <div className="flex items-center justify-between gap-4">
          <span className="text-slate-300">Applications</span>
          <span className="font-mono font-semibold text-slate-50">
            {count.toLocaleString()}
          </span>
        </div>
        <div className="flex items-center justify-between gap-4">
          <span className="text-slate-300">Percentage</span>
          <span className="font-mono font-semibold text-teal-300">
            {percentage.toFixed(2)}%
          </span>
        </div>
      </div>
    </div>
  );
}
