import type { Check } from "@/lib/types";
import { ChevronDownIcon } from "./icons";

const STATUS_META: Record<
  Check["status"],
  { label: string; tone: string }
> = {
  pass: { label: "Geçti", tone: "var(--good)" },
  warn: { label: "Uyarı", tone: "var(--warn)" },
  fail: { label: "Eksik", tone: "var(--bad)" },
  info: { label: "Bilgi", tone: "var(--info)" },
};

export function CheckRow({ check }: { check: Check }) {
  const meta = STATUS_META[check.status] ?? STATUS_META.info;
  return (
    <details className="check-row">
      <summary>
        <span className="status-dot" style={{ background: meta.tone }} />
        <span className="min-w-0 flex-1">
          <span className="check-title block">{check.title}</span>
          <span
            className="mono mt-0.5 block text-[0.62rem] uppercase tracking-[0.1em]"
            style={{ color: meta.tone }}
          >
            {meta.label}
          </span>
        </span>
        <span className="check-points">
          {check.points}/{check.max_points}
        </span>
        <ChevronDownIcon
          size={15}
          className="chev mt-0.5 shrink-0"
          style={{ color: "var(--faint)" }}
        />
      </summary>
      <div className="check-detail">
        {check.detail}
        {check.evidence ? <div className="evidence">{check.evidence}</div> : null}
      </div>
    </details>
  );
}
