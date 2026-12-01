"use client";

import { useRef, useState } from "react";
import { CheckIcon, CopyIcon } from "./icons";

interface CopyCodeProps {
  code: string;
  label?: string;
  language?: string;
}

export function CopyCode({ code, label = "Kopyala", language }: CopyCodeProps) {
  const [copied, setCopied] = useState(false);
  const timer = useRef<number | null>(null);

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
    } catch {
      const textarea = document.createElement("textarea");
      textarea.value = code;
      textarea.style.position = "fixed";
      textarea.style.opacity = "0";
      document.body.appendChild(textarea);
      textarea.select();
      try {
        document.execCommand("copy");
      } finally {
        document.body.removeChild(textarea);
      }
    }
    setCopied(true);
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => setCopied(false), 1800);
  }

  return (
    <div className="code-block">
      <div className="code-head">
        <span>
          {label}
          {language ? ` · ${language}` : ""}
        </span>
        <button
          type="button"
          onClick={copy}
          className="btn btn-ghost btn-sm"
          aria-label="Kodu kopyala"
          style={{ color: copied ? "var(--good)" : "var(--muted)" }}
        >
          {copied ? <CheckIcon size={13} /> : <CopyIcon size={13} />}
          {copied ? "Kopyalandı" : "Kopyala"}
        </button>
      </div>
      <pre>{code}</pre>
    </div>
  );
}
