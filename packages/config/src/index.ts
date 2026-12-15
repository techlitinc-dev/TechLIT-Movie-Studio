import { z } from "zod";

export const executionModeSchema = z.enum(["local", "cloud"]);
export const mediaModelIdSchema = z.enum([
  "minimax_h3_image",
  "gpt_image",
  "minimax_h3_ref2va",
  "minimax_h3_fl2va"
]);

export const browserRuntimeConfigSchema = z.object({
  apiBaseUrl: z.string().url(),
  defaultExecutionMode: executionModeSchema,
  approvedMediaModelIds: z.array(mediaModelIdSchema).readonly()
});

export type BrowserRuntimeConfig = z.infer<typeof browserRuntimeConfigSchema>;
export type MediaModelId = z.infer<typeof mediaModelIdSchema>;
export type ExecutionMode = z.infer<typeof executionModeSchema>;

export function parseBrowserRuntimeConfig(value: unknown): BrowserRuntimeConfig {
  return browserRuntimeConfigSchema.parse(value);
}
