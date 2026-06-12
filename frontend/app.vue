<template>
  <div class="splash">
    <svg width="48" height="48" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <circle cx="24" cy="24" r="24" fill="rgba(0,229,255,0.12)" />
      <path d="M24 10 L24 38 M16 18 L32 18 M14 26 L34 26" stroke="#00e5ff" stroke-width="2.5" stroke-linecap="round" />
      <circle cx="24" cy="34" r="5" stroke="#00e5ff" stroke-width="2.5" fill="none" />
    </svg>
    <h1>NotaBene</h1>
    <p>Digital laboratory notebook</p>
    <span class="badge">v1.0.0 — infrastructure ready</span>
  </div>
</template>

<style>
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

body {
  background: #0e1117;
  color: #e6edf3;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

.splash {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 100dvh;
  gap: 1rem;
  text-align: center;
  padding: 2rem;
}

.splash h1 {
  font-size: 2.5rem;
  font-weight: 700;
  color: #00e5ff;
  letter-spacing: -0.5px;
}

.splash p {
  color: #8b949e;
  font-size: 1rem;
}

.badge {
  margin-top: 0.5rem;
  padding: 0.25rem 0.75rem;
  border-radius: 999px;
  background: rgba(0,229,255,0.12);
  color: #00e5ff;
  font-size: 0.75rem;
  font-family: monospace;
  border: 1px solid rgba(0,229,255,0.3);
}
</style>
