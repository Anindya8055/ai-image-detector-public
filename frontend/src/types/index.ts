// TypeScript types mirroring backend Pydantic schemas (backend/schemas/detection.py)

export interface ImageMetadata {
  width: number;
  height: number;
  format: string | null;
  file_size_bytes: number;
  camera_make: string | null;
  camera_model: string | null;
  software: string | null;
  has_exif: boolean;
  compression_quality_estimate: number | null;
  entropy: number | null;
  exif_raw: Record<string, unknown>;
  ai_generator_signature: string | null;
  editing_software_signature: string | null;
}

export type Verdict = "AI Generated" | "Human" | "AI Edited" | "Unknown";

export interface DetectionResponse {
  id: string;
  ai_probability: number;
  human_probability: number;
  confidence: number;
  verdict: Verdict;
  model_used: string;
  processing_time_ms: number;
  explanation: string[];
  metadata: ImageMetadata;
  thumbnail_url: string | null;
  original_filename: string;
  created_at: string;
}

export interface BatchDetectionResponse {
  batch_id: string;
  total_images: number;
  results: DetectionResponse[];
}

export interface HistoryItem {
  id: string;
  original_filename: string;
  verdict: Verdict;
  ai_probability: number;
  human_probability: number;
  confidence: number;
  model_used: string;
  processing_time_ms: number;
  thumbnail_url: string | null;
  created_at: string;
}

export interface HistoryPage {
  total: number;
  page: number;
  page_size: number;
  items: HistoryItem[];
}

export interface HealthResponse {
  status: string;
  hf_model_loaded: boolean;
  hf_model_name: string | null;
  mode: string;
  database_ok: boolean;
}
