# Railway Configuration Migration Plan (`railway.json` -> IaC / Dashboard)

**Project:** `jubilant-contentment` (`4554c662-e364-456d-8ba9-378d38ab5847`)  
**Environment:** `production` (`fa3a5989-1a40-4a9b-a39e-991c3244203f`)  
**Service:** `NightOwl-Intelligence` (`49818901-e008-42c1-859e-eee1efe84006`)  
**Public URL:** `https://nightowl-intelligence-production.up.railway.app`  
**Volume:** `nightowl-intelligence-volume` mounted at `/app/data/processed` (`0 MB / 500 MB`)  
**CLI Verified:** `railway 5.91.2` (authenticated & linked)  
**Action Taken:** **Non-mutating preview only** — NO production cutover, NO file deletion, NO `.railway/railway.ts` written.

---

## 1. Deprecation Warning & Timeline (Verified vs `docs.railway.com`)

- Railway CLI warning: `Config as Code (railway.json / railway.toml) is deprecated. Existing files keep working until 2027-01-01.`
- **Hard cutoff:** **January 1, 2027** (30 days **before** the January 31, 2027 competition hosting requirement).
- **Post-cutoff impact:** Deployments will **not** fail, but Railway will ignore `railway.json` and rely on settings saved in the Railway dashboard (or `.railway/railway.ts` IaC).

---

## 2. Actual Non-Mutating CLI Inspection Results

### `railway config migrate status`
```text
Migration status
  Environment  production
  IaC file     none — run `railway config migrate --apply`

✓ No services in production read Config as Code.
```

### `railway config migrate --show --variables=unmanaged` (dry-run output)
```ts
import { defineRailway, github, project, service } from "railway/iac";
export const partial = "NightOwl-Intelligence";
export default defineRailway(() => {
  const NightOwlIntelligence = service("NightOwl-Intelligence", {
    source: github("dhanyashreegowdaa/NightOwl-Intelligence", { branch: "main", checkSuites: false }),
    build: { buildEnvironment: "V3", builder: "DOCKERFILE", dockerfilePath: "Dockerfile" },
    healthcheck: "/api/v1/health",
    healthcheckTimeout: 120,
    replicas: { "iad": 1 },
    networking: { privateNetworkEndpoint: "nightowl-intelligence" },
  });

  return project("jubilant-contentment", {
    variables: { managed: false },
    resources: [NightOwlIntelligence],
  });
});
```

---

## 3. Recommended Low-Risk Migration Path (Preserves Domain, Volume & Variables)

Because **no production service is currently locked to Config as Code** (`status` above) and the existing setup is a single service, **Option A (Dashboard Settings)** is the safest pre-deadline choice; **Option B (IaC)** is optional afterward:

### Option A — Save Settings Directly in Railway Dashboard *(Recommended before Jan 1, 2027)*
1. Open Railway → `jubilant-contentment` → `NightOwl-Intelligence` → **Settings**.
2. Confirm these exact fields are saved in the dashboard (do **not** alter domain, variables, or volume):
   - **Builder:** `DOCKERFILE` · **Dockerfile Path:** `Dockerfile`
   - **Branch:** `main` · **Start Command:** *blank*
   - **Healthcheck Path:** `/api/v1/health` · **Healthcheck Timeout:** `120`
   - **Restart Policy:** `ON_FAILURE` (max retries `3`)
   - **Volume:** `nightowl-intelligence-volume` at `/app/data/processed` (`500 MB`)
   - **Public Domain:** `https://nightowl-intelligence-production.up.railway.app`
3. After verifying settings in the dashboard, optionally remove `railway.json` in a separate approved commit (leaving it until after Dec 27 avoids unnecessary risk before submission).

### Option B — Full IaC Migration (`.railway/railway.ts`, optional post-submission)
1. Review generated dry-run output above (confirm `variables: { managed: false }` so existing Railway variables & secrets are untouched).
2. Run `railway config migrate --apply --variables=unmanaged` (writes `.railway/railway.ts` locally only).
3. Run `railway config plan` (inspect diff — confirm domain, volume `/app/data/processed`, and variables are NOT destroyed or replaced).
4. **Only with explicit approval:** run `railway config apply` and remove `railway.json`.
5. **Rollback:** `railway config migrate undo` restores prior Config as Code ownership pointers if needed.
