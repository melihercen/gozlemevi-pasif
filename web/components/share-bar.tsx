"use client";

import { useEffect, useState } from "react";
import { PUBLIC_API_BASE } from "@/lib/api";
import { CheckIcon, CopyIcon, ExternalIcon } from "./icons";

interface ShareBarProps {
  domain: string;
  grade: string;
  score: number;
  badgePath: string;
}

export function ShareBar({ domain, grade, score, badgePath }: ShareBarProps) {
  const [origin, setOrigin] = useState("");
  const [copied, setCopied] = useState<"link" | "html" | "md" | null>(null);

  useEffect(() => {
    setOrigin(window.location.origin);
  }, []);

  const badgeUrl = `${PUBLIC_API_BASE}${badgePath}`;
  const reportPath = `/rapor/${encodeURIComponent(domain)}`;
  const absoluteBadge = /^https?:\/\//.test(badgeUrl)
    ? badgeUrl
    : `${origin}${badgeUrl}`;
  const htmlSnippet = `<a href="${origin}${reportPath}" target="_blank" rel="noopener">\n  <img src="${absoluteBadge}" alt="Güvenlik Skoru: ${grade} (${score}/100)" height="28" />\n</a>`;
  const markdownSnippet = `[![Güvenlik Skoru: ${grade}](${absoluteBadge})](${origin}${reportPath})`;

  async function copy(kind: "link" | "html" | "md", value: string) {
    try {
      await navigator.clipboard.writeText(value);
    } catch {
      /* pano izni yoksa sessizce geç */
      return;
    }
    setCopied(kind);
    window.setTimeout(() => setCopied(null), 1800);
  }

  return (
    <div className="mt-5">
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => copy("link", `${origin}${reportPath}`)}
          className="btn btn-sm"
        >
          {copied === "link" ? <CheckIcon size={14} /> : <CopyIcon size={14} />}
          {copied === "link" ? "Bağlantı kopyalandı" : "Rapor bağlantısını kopyala"}
        </button>
        <a
          href={badgeUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="btn btn-sm"
        >
          <ExternalIcon size={14} />
          Rozeti aç
        </a>
      </div>

      <div
        className="mt-4 flex flex-col gap-3 rounded-xl border p-4"
        style={{ borderColor: "var(--border)", background: "var(--surface-2)" }}
      >
        <div className="flex flex-wrap items-center gap-3">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={badgeUrl}
            alt={`Güvenlik skoru rozeti: ${grade} (${score}/100)`}
            height={28}
          />
          <span className="text-[0.74rem]" style={{ color: "var(--muted)" }}>
            Dinamik SVG rozet — sitenize ekleyebilirsiniz.
          </span>
        </div>
        <div
          role="button"
          tabIndex={0}
          onClick={() => copy("html", htmlSnippet)}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault();
              copy("html", htmlSnippet);
            }
          }}
          className="code-block text-left"
          style={{ cursor: "pointer" }}
          aria-label="Rozet HTML kodunu kopyala"
        >
          <span className="code-head">
            <span>HTML gömme kodu</span>
            <span style={{ color: copied === "html" ? "var(--good)" : "var(--muted)" }}>
              {copied === "html" ? "Kopyalandı" : "Kopyala"}
            </span>
          </span>
          <pre className="whitespace-pre-wrap break-all">{htmlSnippet}</pre>
        </div>
        <div
          role="button"
          tabIndex={0}
          onClick={() => copy("md", markdownSnippet)}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault();
              copy("md", markdownSnippet);
            }
          }}
          className="code-block text-left"
          style={{ cursor: "pointer" }}
          aria-label="Rozet Markdown kodunu kopyala"
        >
          <span className="code-head">
            <span>Markdown</span>
            <span style={{ color: copied === "md" ? "var(--good)" : "var(--muted)" }}>
              {copied === "md" ? "Kopyalandı" : "Kopyala"}
            </span>
          </span>
          <pre className="whitespace-pre-wrap break-all">{markdownSnippet}</pre>
        </div>
      </div>
    </div>
  );
}
