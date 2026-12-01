"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { cleanDomain } from "@/lib/api";
import { ArrowRightIcon, SearchIcon } from "./icons";

interface SearchBoxProps {
  defaultValue?: string;
  autoFocus?: boolean;
}

export function SearchBox({ defaultValue = "", autoFocus = false }: SearchBoxProps) {
  const router = useRouter();
  const [value, setValue] = useState(defaultValue);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const domain = cleanDomain(value);
    if (!domain || !domain.includes(".") || domain.includes(" ")) {
      setError("Geçerli bir alan adı girin — örn. ornek.com");
      return;
    }
    setError(null);
    setPending(true);
    router.push(`/rapor/${encodeURIComponent(domain)}`);
  }

  return (
    <div className="w-full">
      <form onSubmit={onSubmit} className="search-shell" role="search">
        <SearchIcon size={18} className="shrink-0" style={{ color: "var(--faint)" }} />
        <input
          className="search-input"
          value={value}
          onChange={(event) => setValue(event.target.value)}
          placeholder="ornek.com"
          aria-label="Taranacak alan adı"
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          autoFocus={autoFocus}
        />
        <button type="submit" className="btn btn-primary" disabled={pending}>
          {pending ? "Taranıyor…" : "Karnemi gör"}
          <ArrowRightIcon size={16} />
        </button>
      </form>
      {error ? (
        <p className="mt-2 text-[0.78rem]" style={{ color: "var(--bad)" }}>
          {error}
        </p>
      ) : (
        <p className="mt-2.5 flex items-center gap-2 text-[0.72rem]" style={{ color: "var(--faint)" }}>
          <span className="live-dot" style={{ background: "var(--accent)" }} />
          Pasif tarama · kayıt gerekmez · ortalama 10 sn
        </p>
      )}
    </div>
  );
}
