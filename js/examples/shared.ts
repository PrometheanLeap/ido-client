/**
 * Shared utilities for Ido JS example scripts.
 *
 * Mirrors `python/examples/_shared.py`.
 */

import * as fs from "node:fs";
import * as path from "node:path";

// ── Operational instructions ─────────────────────────────────

const OP_PARK = "Once you have sent the surface, reply with exactly: TERMINATE";
const OP_INLINE = ""; // agent polls via ido_check_task
const OP_NOTIFY = ""; // no wait needed

// ── Scenarios ────────────────────────────────────────────────

interface Scenario {
  userPrompt: string;
  parkContext: string;
  resumeContext: string;
}

const SCENARIOS: Record<string, Scenario> = {
  expense: {
    userPrompt:
      "I need approval for a $1,200 annual GitHub Copilot Enterprise licence. Build the business case and submit it for manager approval.",
    parkContext:
      "You are an expense management assistant. " +
      "Your task: submit a $1,200 GitHub Copilot Enterprise annual licence for manager approval. " +
      "Business case: reduces developer boilerplate time by ~30%; pays back in under two weeks per developer.",
    resumeContext:
      "You are an expense management assistant. " +
      "The manager has responded to the GitHub Copilot approval request. " +
      "If approved: confirm and provide purchase steps. " +
      "If rejected: acknowledge and suggest a lower-cost alternative.",
  },
  stock: {
    userPrompt:
      "Review today's tech stock performance for AAPL, MSFT, and NVDA, then ask me whether I want to make any trades.",
    parkContext: "You are a portfolio assistant.",
    resumeContext:
      "Confirm the trade details, estimate cost or proceeds, and confirm it is queued.",
  },
  reschedule: {
    userPrompt:
      "The team outdoor lunch is booked for tomorrow at noon. Check the weather and ask the user whether we should keep it or move it.",
    parkContext: "You are a scheduling assistant.",
    resumeContext:
      "The user has decided about the outdoor lunch. " +
      "If rescheduled: confirm the new slot and draft a short message to the team. " +
      "If keeping: note the weather risk and suggest a backup plan.",
  },
  form_demo: {
    userPrompt:
      `Ask ${process.env["IDO_USER_ID"] ?? "the user"} for their name and favourite colour.`,
    parkContext: "You are a friendly assistant.",
    resumeContext:
      "Greet the user by name and comment warmly on their favourite colour.",
  },

  // ── Rich scenarios — agent discovers layouts from skills guide ──

  deploy: {
    userPrompt:
      "Release v2.4.0 is ready for production. 23 commits, 47 files changed. " +
      "Auth OIDC refresh (medium risk), new /api/v2/surfaces endpoint (low risk), " +
      "DB migration adding indexes (medium risk), dashboard redesign (low risk). " +
      "CI passed, staging verified. Submit for manager approval.",
    parkContext: "You are a DevOps release manager.",
    resumeContext: "The manager has responded to the deployment approval.",
  },
  budget: {
    userPrompt:
      "Marketing requests $45,000 for Q3 digital campaign. " +
      "Breakdown: Google Ads $18k, LinkedIn Ads $12k, Content $8k, " +
      "Landing page $4k, Analytics $3k. Q2 drove 340% ROI. " +
      "Already approved by Manager and Finance Lead — needs CFO sign-off.",
    parkContext: "You are a finance approval assistant.",
    resumeContext: "The CFO has responded to the budget request.",
  },
  product: {
    userPrompt:
      "Show me our Q2 product catalogue. We have 4 SKUs: " +
      "CloudSync Pro ($29/mo, 4.8★, bestseller), CloudSync Basic ($9/mo, 4.5★), " +
      "DataViz Enterprise ($199/mo, 4.9★), and API Gateway ($49/mo, 4.6★). " +
      "Include a comparison grid and let me pick which to promote next quarter.",
    parkContext: "You are a product marketing assistant.",
    resumeContext: "The user has selected products to promote.",
  },
  incident: {
    userPrompt:
      "Critical incident: payment-processing latency spiked to 2.3s at 14:32 UTC. " +
      "Affected services: Stripe API, order-confirmation queue. " +
      "Recovery team engaged. Current status: investigating. Severity: critical. " +
      "Notify the on-call manager immediately — no response needed.",
    parkContext: "You are an incident response assistant.",
    resumeContext: "",
  },
  conference: {
    userPrompt:
      "Register me for DevCon 2026. Options: General ($299), VIP ($799), " +
      "Workshop ($499). I need to provide name, email, ticket choice, " +
      "dietary requirements, and t-shirt size (S-XXL).",
    parkContext: "You are a conference registration assistant.",
    resumeContext: "Confirm the registration and calculate any extras.",
  },
  contract: {
    userPrompt:
      "Draft a software licence agreement for Acme Corp. " +
      "Term: 12 months, seats: 50, price: $75,000. " +
      "They need to sign off on the terms, enter their company name and tax ID, " +
      "and upload a purchase order. Include a signature block.",
    parkContext: "You are a contract management assistant.",
    resumeContext: "Process the signed agreement and confirm execution.",
  },
};

export function getScenario(name?: string): Scenario {
  const key = name ?? process.env["IDO_SCENARIO"] ?? "form_demo";
  return SCENARIOS[key] ?? SCENARIOS["form_demo"]!;
}

export function getSystemPrompt(
  mode: string = "default",
  scenario?: string,
): string {
  const envPrompt = process.env["IDO_SYSTEM_PROMPT"];
  if (envPrompt) return envPrompt;

  const sc = getScenario(scenario);
  if (mode === "park") return `${sc.parkContext}\n\n${OP_PARK}`;
  if (mode === "resume") return sc.resumeContext;
  if (mode === "inline" || mode === "notify") {
    return sc.parkContext;
  }
  return (
    "You are a helpful AI assistant. Use Ido tools when you need human input. " +
    "Call ido_get_skills_guide first. Do NOT include a2ui_layout."
  );
}

export function getUserPrompt(scenario?: string): string {
  const envPrompt = process.env["IDO_USER_PROMPT"];
  if (envPrompt) return envPrompt;

  const filePath = process.env["IDO_USER_PROMPT_FILE"];
  if (filePath && fs.existsSync(filePath)) {
    return fs.readFileSync(filePath, "utf-8").trim();
  }

  return getScenario(scenario).userPrompt;
}

// ── Connection helpers ───────────────────────────────────────

export function getIdoConnection(): { baseUrl: string; apiKey: string } {
  return {
    baseUrl: (process.env["IDO_BASE_URL"] ?? "http://localhost:8645").replace(
      /\/+$/,
      "",
    ),
    apiKey: process.env["IDO_API_KEY"] ?? "",
  };
}

export function getLlmConfig(): {
  model: string;
  apiKey: string;
  baseUrl: string;
  temperature: number;
} {
  return {
    model: process.env["LLM_MODEL"] ?? "",
    apiKey: process.env["LLM_API_KEY"] ?? "",
    baseUrl: process.env["LLM_BASE_URL"] ?? "",
    temperature: Number(process.env["LLM_TEMPERATURE"] ?? "0"),
  };
}

export function getIdoWebUrl(): string {
  const base = process.env["IDO_BASE_URL"] ?? "http://localhost:8645";
  return base.replace(":8645", ":5173");
}

// ── Session history ──────────────────────────────────────────

export function saveSessionHistory(
  framework: string,
  history: Array<{ role: string; content: string }>,
): void {
  const p = `/tmp/ido_${framework}_history.json`;
  fs.writeFileSync(p, JSON.stringify(history, null, 2));
}

export function loadSessionHistory(
  framework: string,
): Array<{ role: string; content: string }> {
  const p = `/tmp/ido_${framework}_history.json`;
  if (fs.existsSync(p)) {
    return JSON.parse(fs.readFileSync(p, "utf-8")) as Array<{
      role: string;
      content: string;
    }>;
  }
  return [];
}

export function formatHistoryContext(
  history: Array<{ role: string; content: string }>,
): string {
  if (history.length === 0) return "(no prior conversation)";
  return history
    .map((entry) => `[${entry.role}]: ${entry.content.slice(0, 300)}`)
    .join("\n");
}

// ── Printing ─────────────────────────────────────────────────

export function printBanner(
  patternNum: number | string,
  patternName: string,
  framework: string,
  userPrompt: string,
): void {
  console.log(`\n  [${patternNum}] ${framework} — ${patternName}`);
  console.log(`  Prompt: ${userPrompt}\n${"-".repeat(60)}`);
}

export function printResumeBanner(
  framework: string,
  stateRef: string,
  taskId: string,
  humanInput: Record<string, unknown>,
): void {
  console.log(`\n${"=".repeat(60)}`);
  console.log(`  [${framework}] Resuming for task ${taskId.slice(0, 16)}...`);
  console.log(`  State: ${stateRef}`);
  console.log(`  Human input: ${JSON.stringify(humanInput)}`);
  console.log(`${"-".repeat(60)}`);
}
