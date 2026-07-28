/**
 * LangChain.js — Resume callback.
 *
 * Invoked by the resume dispatcher when a human responds to a parked task.
 */

import {
  getSystemPrompt,
  loadSessionHistory,
  formatHistoryContext,
  printResumeBanner,
} from "../shared.js";
import { makeContext, runAgent } from "./config.js";
import type { Task } from "../../src/models.js";

export async function onResume(
  task: Task,
  scenario?: string,
): Promise<void> {
  const { agent } = await makeContext("resume", scenario);

  const humanInput = (task.artifacts as Record<string, unknown>) ?? {};
  printResumeBanner("LangChain.js", "poll", task.id, humanInput);

  const prompt = `The human has responded: ${JSON.stringify(humanInput)}. Process this response.`;
  const response = await runAgent(agent, prompt);
  console.log(`  Agent: ${response.slice(0, 300)}`);
}
