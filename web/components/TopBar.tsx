"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { getApiBase, setApiBase } from "@/lib/api";

export default function TopBar() {
  const [open, setOpen] = useState(false);
  const [url, setUrl] = useState("");
  const [status, setStatus] = useState<"live" | "demo" | "?">("?");

  useEffect(() => {
    const base = getApiBase();
    setUrl(base);
    if (!base) return setStatus("demo");
    fetch(base + "/health", { cache: "no-store" })
      .then((r) => setStatus(r.ok ? "live" : "demo"))
      .catch(() => setStatus("demo"));
  }, []);

  return (
    <header className="topbar">
      <Link href="/" className="title">
        Komplikace <span>mezi řádky</span>
      </Link>
      <span className="pill hide-sm">Clavien–Dindo · FN Brno</span>
      <div className="spacer" />
      <span className="pill" title={url || "bez API – statická demo data"}>
        {status === "live" ? "● živé API" : status === "demo" ? "○ demo data" : "…"}
      </span>
      <button className="btn ghost" style={{ color: "#fff", borderColor: "rgba(255,255,255,.3)" }} onClick={() => setOpen(true)} aria-label="Nastavení API">
        ⚙
      </button>
      {open && (
        <div className="modal-bg" role="dialog" aria-modal="true" aria-labelledby="api-title" onClick={() => setOpen(false)}>
          <div className="card pad modal" onClick={(e) => e.stopPropagation()} style={{ color: "var(--text)" }}>
            <h2 id="api-title">Adresa API (Raspberry Pi)</h2>
            <label className="small muted" htmlFor="api-url">URL backendu, např. https://xxxx.trycloudflare.com. Prázdné = demo data.</label>
            <input id="api-url" type="url" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://…" />
            <div className="row" style={{ marginTop: 12, justifyContent: "flex-end" }}>
              <button className="btn" onClick={() => setOpen(false)}>Zavřít</button>
              <button className="btn primary" onClick={() => { setApiBase(url); window.location.reload(); }}>Uložit a načíst</button>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
