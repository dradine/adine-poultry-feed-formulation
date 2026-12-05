import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import AuthGate from "./AuthGate";
import { AuthWorkspaceProvider } from "./lib/auth";
import "./styles.css";

function openOfflineAssetDatabase(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open("adineh-offline-assets-v1", 1);
    request.onupgradeneeded = () => {
      if (!request.result.objectStoreNames.contains("assets")) request.result.createObjectStore("assets");
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error("Could not open offline asset database"));
  });
}

async function cacheHighsWasmForOfflineUse(): Promise<void> {
  if (!navigator.onLine) return;
  const stablePath = "/solver-assets/highs.wasm";
  const response = await fetch(stablePath, { cache: "reload" });
  if (!response.ok) throw new Error("Could not fetch HiGHS WASM for offline storage: HTTP " + response.status);
  const buffer = await response.arrayBuffer();
  if (buffer.byteLength < 100_000) throw new Error("HiGHS WASM payload is unexpectedly small");
  const db = await openOfflineAssetDatabase();
  const keys = new Set([stablePath, new URL(response.url).pathname]);
  await new Promise<void>((resolve, reject) => {
    const transaction = db.transaction("assets", "readwrite");
    const store = transaction.objectStore("assets");
    for (const key of keys) store.put(buffer, key);
    transaction.oncomplete = () => { db.close(); resolve(); };
    transaction.onerror = () => { db.close(); reject(transaction.error || new Error("Could not persist HiGHS WASM")); };
    transaction.onabort = () => { db.close(); reject(transaction.error || new Error("HiGHS WASM storage transaction aborted")); };
  });
}

if (import.meta.env.PROD && "serviceWorker" in navigator) {
  void navigator.serviceWorker.register("/sw.js", { scope: "/", updateViaCache: "none" })
    .catch((error) => console.error("PWA service worker registration failed", error));
  void cacheHighsWasmForOfflineUse()
    .catch((error) => { if (navigator.onLine) console.error("PWA HiGHS offline cache bootstrap failed", error); });
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <AuthWorkspaceProvider>
      <AuthGate><App /></AuthGate>
    </AuthWorkspaceProvider>
  </React.StrictMode>
);
