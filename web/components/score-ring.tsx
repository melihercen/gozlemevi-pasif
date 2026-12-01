import { gradeColor } from "@/lib/types";

interface ScoreRingProps {
  score: number;
  grade: string;
  size?: number;
  stroke?: number;
}

export function ScoreRing({ score, grade, size = 176, stroke = 10 }: ScoreRingProps) {
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circumference * (1 - clamped / 100);
  const color = gradeColor(grade);

  return (
    <div
      className="relative shrink-0"
      style={{ width: size, height: size }}
      role="img"
      aria-label={`Güvenlik skoru ${score} / 100, not ${grade}`}
    >
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--surface-2)"
          strokeWidth={stroke}
        />
        <circle
          className="score-ring-value"
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ filter: `drop-shadow(0 0 12px ${color}55)` }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center gap-0.5">
        <span
          className="mono leading-none"
          style={{ fontSize: size * 0.27, fontWeight: 600, color }}
        >
          {score}
        </span>
        <span
          className="mono text-[0.6rem] uppercase tracking-[0.16em]"
          style={{ color: "var(--faint)" }}
        >
          100 üzerinden
        </span>
        <span
          className="mono mt-1 rounded-md border px-2 py-0.5 text-[0.8rem] font-bold"
          style={{
            color,
            borderColor: `${color}55`,
            background: `${color}18`,
          }}
        >
          {grade}
        </span>
      </div>
    </div>
  );
}
