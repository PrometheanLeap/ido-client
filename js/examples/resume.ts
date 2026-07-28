/**
 * Framework-agnostic poll/callback resume dispatcher.
 *
 * Usage::
 *
 *     npx tsx examples/resume.ts --poll \\
 *         --resume-script examples/raw/resume.ts
 *
 *     npx tsx examples/resume.ts --callback \\
 *         --resume-script examples/raw/resume.ts
 */

import { IdoClient } from "ido-client";
import { getIdoConnection } from "./shared.js";

async function main(): Promise<void> {
  const args = process.argv.slice(2);
  const mode = args.includes("--callback") ? "callback" : "poll";
  const scriptIdx = args.indexOf("--resume-script");
  const scenario = args.includes("--scenario")
    ? args[args.indexOf("--scenario") + 1]
    : undefined;

  if (scriptIdx === -1) {
    console.error("Usage: npx tsx examples/resume.ts --poll|--callback --resume-script <path> [--scenario <name>]");
    process.exit(1);
  }

  const resumeScript = args[scriptIdx + 1];
  if (!resumeScript) {
    console.error("Missing --resume-script path");
    process.exit(1);
  }

  const conn = getIdoConnection();
  const client = new IdoClient({
    baseUrl: conn.baseUrl,
    apiKey: conn.apiKey,
  });

  console.log(`\n  [Resume Dispatcher] Mode: ${mode}`);
  console.log(`  Watching for completed tasks...\n`);

  // For now: list tasks, find completed ones, invoke resume script.
  // In production, poll or use a webhook server.
  const tasks = await client.listTasks();
  const completed = tasks.filter(
    (t) => t.status === "TASK_STATE_COMPLETED" || t.status === "TASK_STATE_REJECTED",
  );

  if (completed.length === 0) {
    console.log("  No completed tasks found. Run a park script first.");
    return;
  }

  for (const task of completed) {
    const fullTask = await client.getTask(task.id);
    console.log(`  Task ${task.id}: status=${fullTask.status}`);

    // Dynamically import the resume script
    const mod = await import(resumeScript);
    if (mod.onResume) {
      await mod.onResume(fullTask, scenario);
    } else {
      console.log(`  Warning: ${resumeScript} does not export onResume()`);
    }
  }
}

main().catch(console.error);
