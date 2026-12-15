export type ExecutionMode = "local" | "cloud";

export type MediaModelId =
  | "minimax_h3_image"
  | "gpt_image"
  | "minimax_h3_ref2va"
  | "minimax_h3_fl2va";

export interface ProviderCapability {
  id: string;
  modality: "image" | "video_audio";
  adapters: string[];
  enabled: boolean;
}

export interface MediaModelResponse extends ProviderCapability {}

export interface HealthStatus {
  status: "ok";
  service: string;
}

export interface JobEnvelope<TRequest = Record<string, unknown>> {
  job_id: string;
  workspace_id: string;
  project_id: string;
  kind: "story" | "image" | "video" | "lora_import" | "postprocess" | "export";
  state: string;
  idempotency_key: string;
  request: TRequest;
  policy_snapshot: Record<string, unknown>;
  trace_id: string;
}

export interface ApiError {
  error: {
    code: string;
    message: string;
    request_id: string;
    details?: Record<string, unknown>;
  };
}

export interface CloudPodSummary {
  id: string;
  name: string;
  template_id: string;
  gpu: string;
  data_center: string;
  network_volume_id: string;
  runtime_state: string;
  health: "unknown" | "healthy" | "unhealthy";
}

export type { paths } from "./openapi";
