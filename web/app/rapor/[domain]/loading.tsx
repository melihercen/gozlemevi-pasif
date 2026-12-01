export default function Loading() {
  return (
    <main className="shell py-8">
      <div className="h-8 w-28 animate-pulse rounded-lg bg-[var(--surface-2)]" />
      <div className="card mt-4 p-8">
        <div className="flex flex-col items-center gap-8 md:flex-row">
          <div className="h-[176px] w-[176px] animate-pulse rounded-full bg-[var(--surface-2)]" />
          <div className="w-full flex-1">
            <div className="h-3 w-28 animate-pulse rounded bg-[var(--surface-2)]" />
            <div className="mt-4 h-9 w-3/4 animate-pulse rounded-lg bg-[var(--surface-2)]" />
            <div className="mt-4 h-3 w-full max-w-xl animate-pulse rounded bg-[var(--surface-2)]" />
            <div className="mt-2 h-3 w-2/3 animate-pulse rounded bg-[var(--surface-2)]" />
            <div className="mt-6 flex gap-2">
              <div className="h-9 w-36 animate-pulse rounded-lg bg-[var(--surface-2)]" />
              <div className="h-9 w-32 animate-pulse rounded-lg bg-[var(--surface-2)]" />
            </div>
          </div>
        </div>
      </div>

      <div className="mt-10 flex items-center gap-3">
        <span className="live-dot" />
        <span className="mono text-[0.75rem]" style={{ color: "var(--muted)" }}>
          Pasif sorgular çalışıyor: DNS · TLS · HTTP · CT
        </span>
      </div>

      <div className="mt-5 grid gap-3 lg:grid-cols-2">
        {[0, 1, 2, 3].map((index) => (
          <div key={index} className="card p-5">
            <div className="h-4 w-2/3 animate-pulse rounded bg-[var(--surface-2)]" />
            <div className="mt-3 h-3 w-full animate-pulse rounded bg-[var(--surface-2)]" />
            <div className="mt-2 h-2 w-full animate-pulse rounded bg-[var(--surface-2)]" />
            <div className="mt-4 space-y-3">
              {[0, 1, 2].map((row) => (
                <div
                  key={row}
                  className="h-8 w-full animate-pulse rounded bg-[var(--surface-2)]"
                />
              ))}
            </div>
          </div>
        ))}
      </div>
    </main>
  );
}
