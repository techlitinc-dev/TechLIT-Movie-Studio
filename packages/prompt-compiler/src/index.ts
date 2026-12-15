export type PromptLane = "image" | "video" | "acting";

export interface PromptSourceRevision {
  recordId: string;
  revision: number;
  contentHash: string;
  inclusionReason: string;
}

export interface PromptCompileInput {
  lane: PromptLane;
  shotId: string;
  promptRevision: number;
  sourceRevisions: readonly PromptSourceRevision[];
}

export interface CompiledPrompt {
  lane: PromptLane;
  shotId: string;
  content: string;
  sourceRevisionCount: number;
  promptHash: string;
}

export async function compilePrompt(_input: PromptCompileInput): Promise<CompiledPrompt> {
  throw new Error("Prompt compiler implementation belongs to Phase 03.");
}
