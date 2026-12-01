import { CATEGORY_META, type Category } from "@/lib/types";
import { CheckRow } from "./check-row";

export function CategoryCard({ category }: { category: Category }) {
  const meta = CATEGORY_META[category.key];
  const tone = meta?.tone ?? "var(--accent)";
  const pct = Math.round((category.score / category.max_points) * 100);

  return (
    <div className="card p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="text-[0.93rem] font-semibold leading-snug">{category.title}</h3>
          <p className="mt-1 text-[0.73rem] leading-relaxed text-muted">
            {category.description}
          </p>
        </div>
        <div className="shrink-0 text-right">
          <span className="mono text-[1.05rem] font-semibold" style={{ color: tone }}>
            {category.score}
          </span>
          <span className="mono text-[0.68rem]" style={{ color: "var(--faint)" }}>
            /{category.max_points}
          </span>
        </div>
      </div>

      <div className="progress mt-3">
        <span style={{ width: `${Math.max(2, pct)}%`, background: tone }} />
      </div>

      <div className="mt-2.5 flex flex-col">
        {category.checks.map((check) => (
          <CheckRow key={check.id} check={check} />
        ))}
      </div>
    </div>
  );
}
