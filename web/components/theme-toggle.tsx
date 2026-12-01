"use client";

import { useEffect, useState } from "react";
import { MoonIcon, SunIcon } from "./icons";

export function ThemeToggle() {
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    const stored = window.localStorage.getItem("gg-theme");
    const isLight = stored === "light";
    setTheme(isLight ? "light" : "dark");
    document.documentElement.classList.toggle("light", isLight);
    document.documentElement.classList.toggle("dark", !isLight);
  }, []);

  function toggle() {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    document.documentElement.classList.toggle("light", next === "light");
    document.documentElement.classList.toggle("dark", next === "dark");
    window.localStorage.setItem("gg-theme", next);
  }

  return (
    <button
      type="button"
      onClick={toggle}
      className="btn btn-ghost"
      aria-label={theme === "dark" ? "Açık temaya geç" : "Koyu temaya geç"}
      title={theme === "dark" ? "Açık tema" : "Koyu tema"}
      style={{ padding: "0.5rem", borderRadius: 10 }}
    >
      {mounted && theme === "light" ? <SunIcon size={17} /> : <MoonIcon size={17} />}
    </button>
  );
}
