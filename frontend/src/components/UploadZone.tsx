import { useCallback, useRef, useState } from "react";
import type { DragEvent } from "react";

interface UploadZoneProps {
  onFileSelected: (file: File) => void;
  disabled?: boolean;
}

const ACCEPTED = ["image/jpeg", "image/png", "image/webp", "image/tiff"];

function UploadIcon() {
  return (
    <svg viewBox="0 0 48 48" className="w-12 h-12">
      <defs>
        <linearGradient id="upload-grad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#8b5cf6" />
          <stop offset="100%" stopColor="#22d3ee" />
        </linearGradient>
      </defs>
      <rect x="6" y="6" width="36" height="36" rx="10" fill="url(#upload-grad)" opacity="0.12" />
      <path
        d="M24 30V16M24 16L18 22M24 16L30 22"
        stroke="url(#upload-grad)"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path d="M15 33H33" stroke="url(#upload-grad)" strokeWidth="2.4" strokeLinecap="round" />
    </svg>
  );
}

export function UploadZone({ onFileSelected, disabled }: UploadZoneProps) {
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFiles = useCallback(
    (files: FileList | null) => {
      if (!files || files.length === 0) return;
      const file = files[0];
      if (!ACCEPTED.includes(file.type) && file.type !== "") {
        // Allow unknown mime types too (e.g. some browsers omit type for tiff)
      }
      onFileSelected(file);
    },
    [onFileSelected]
  );

  const onDrop = useCallback(
    (e: DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setDragOver(false);
      if (disabled) return;
      handleFiles(e.dataTransfer.files);
    },
    [disabled, handleFiles]
  );

  const onPaste = useCallback(
    (e: React.ClipboardEvent<HTMLDivElement>) => {
      if (disabled) return;
      const items = e.clipboardData?.items;
      if (!items) return;
      for (const item of items) {
        if (item.type.startsWith("image/")) {
          const file = item.getAsFile();
          if (file) onFileSelected(file);
          break;
        }
      }
    },
    [disabled, onFileSelected]
  );

  return (
    <div
      tabIndex={0}
      onDrop={onDrop}
      onDragOver={(e) => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onPaste={onPaste}
      onClick={() => !disabled && inputRef.current?.click()}
      className={`group relative overflow-hidden flex flex-col items-center justify-center gap-4 rounded-2xl
        px-8 py-20 text-center cursor-pointer select-none transition-all duration-200
        ${disabled ? "opacity-50 pointer-events-none" : ""}
        ${
          dragOver
            ? "bg-accent/[0.07] shadow-glow"
            : "bg-bg-panel/60 hover:bg-bg-panel shadow-panel hover:shadow-glow"
        }`}
      style={{
        border: "1px solid transparent",
        backgroundImage: dragOver
          ? "linear-gradient(#0e1018, #0e1018), linear-gradient(135deg, #8b5cf6, #22d3ee)"
          : "linear-gradient(rgba(14,16,24,0.6), rgba(14,16,24,0.6)), linear-gradient(135deg, #23263a, #23263a)",
        backgroundOrigin: "border-box",
        backgroundClip: "padding-box, border-box",
      }}
    >
      {dragOver && (
        <div className="absolute inset-x-0 top-0 h-full pointer-events-none overflow-hidden">
          <div className="h-24 w-full bg-gradient-to-b from-accent-cyan/25 to-transparent animate-scan" />
        </div>
      )}
      <input
        ref={inputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp,image/tiff"
        className="hidden"
        onChange={(e) => handleFiles(e.target.files)}
      />
      <div className="transition-transform duration-200 group-hover:scale-110">
        <UploadIcon />
      </div>
      <div className="space-y-1.5">
        <p className="text-base font-medium text-slate-100">
          Drop an image, <span className="text-accent-cyan">browse</span>, or paste from clipboard
        </p>
        <p className="text-sm text-slate-500 font-mono">JPG · PNG · WEBP · TIFF &middot; up to 20MB</p>
      </div>
    </div>
  );
}
