import type { ImageMetadata } from "../types";

interface MetadataPanelProps {
  metadata: ImageMetadata;
  processingTimeMs: number;
}

function Field({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex flex-col gap-0.5 py-2">
      <span className="text-[11px] uppercase tracking-wide text-slate-500">{label}</span>
      <span className="font-mono text-sm text-slate-200">{value}</span>
    </div>
  );
}

export function MetadataPanel({ metadata, processingTimeMs }: MetadataPanelProps) {
  const hasCameraInfo = metadata.camera_make || metadata.camera_model;

  return (
    <div className="panel p-4 space-y-4">
      <h3 className="label-caps">Metadata</h3>

      {metadata.ai_generator_signature && (
        <div className="rounded-xl border border-ai/30 bg-ai/10 px-4 py-3 flex items-start gap-3">
          <span className="text-ai text-lg leading-none mt-0.5">◈</span>
          <div>
            <div className="text-ai font-medium text-sm">AI generation tool detected in metadata</div>
            <div className="font-mono text-sm text-slate-200 mt-0.5">{metadata.ai_generator_signature}</div>
          </div>
        </div>
      )}

      {metadata.editing_software_signature && !metadata.ai_generator_signature && (
        <div className="rounded-xl border border-warn/30 bg-warn/10 px-4 py-3 flex items-start gap-3">
          <span className="text-warn text-lg leading-none mt-0.5">◐</span>
          <div>
            <div className="text-warn font-medium text-sm">Editing software detected in metadata</div>
            <div className="font-mono text-sm text-slate-200 mt-0.5">{metadata.editing_software_signature}</div>
          </div>
        </div>
      )}

      {hasCameraInfo ? (
        <div className="rounded-xl border border-human/30 bg-human/10 px-4 py-3 flex items-start gap-3">
          <span className="text-human text-lg leading-none mt-0.5">◉</span>
          <div>
            <div className="text-human font-medium text-sm">Camera / device metadata found</div>
            <div className="font-mono text-sm text-slate-200 mt-0.5">
              {[metadata.camera_make, metadata.camera_model].filter(Boolean).join(" ")}
            </div>
          </div>
        </div>
      ) : (
        !metadata.ai_generator_signature && (
          <div className="rounded-xl border border-border bg-bg-elevated/60 px-4 py-3 text-sm text-slate-400">
            No camera/phone metadata found &mdash; either stripped, or the image never carried it (common for
            screenshots, downloads, and AI-generated images).
          </div>
        )
      )}

      <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-4 divide-y divide-border/60 sm:divide-y-0">
        <Field label="Resolution" value={`${metadata.width}×${metadata.height}`} />
        <Field label="Format" value={metadata.format ?? "Unknown"} />
        <Field label="File Size" value={`${(metadata.file_size_bytes / 1024).toFixed(1)} KB`} />
        <Field label="Processing Time" value={`${processingTimeMs.toFixed(1)} ms`} />
        <Field label="EXIF Present" value={metadata.has_exif ? "Yes" : "No"} />
        {metadata.camera_make && <Field label="Camera Make" value={metadata.camera_make} />}
        {metadata.camera_model && <Field label="Camera Model" value={metadata.camera_model} />}
        {metadata.software && <Field label="Software Tag" value={metadata.software} />}
        {metadata.compression_quality_estimate != null && (
          <Field label="Est. JPEG Quality" value={metadata.compression_quality_estimate} />
        )}
        {metadata.entropy != null && <Field label="Entropy" value={metadata.entropy} />}
      </div>
    </div>
  );
}
