/**
 * Drag-and-drop STL upload zone with click-to-browse fallback.
 */

import { useCallback, useRef, useState } from "react";

interface DropZoneProps {
  onFiles: (files: File[]) => void;
  multiple?: boolean;
  disabled?: boolean;
}

export default function DropZone({ onFiles, multiple = false, disabled }: DropZoneProps) {
  const [active, setActive] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const filterStl = (files: FileList | File[]) =>
    Array.from(files).filter((f) => f.name.toLowerCase().endsWith(".stl"));

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setActive(false);
      if (disabled) return;
      const stl = filterStl(e.dataTransfer.files);
      if (stl.length) onFiles(stl);
    },
    [disabled, onFiles]
  );

  return (
    <div
      className={`dropzone ${active ? "active" : ""}`}
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) setActive(true);
      }}
      onDragLeave={() => setActive(false)}
      onDrop={handleDrop}
      onClick={() => !disabled && inputRef.current?.click()}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => e.key === "Enter" && inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".stl"
        multiple={multiple}
        hidden
        onChange={(e) => {
          const stl = filterStl(e.target.files || []);
          if (stl.length) onFiles(stl);
          e.target.value = "";
        }}
      />
      <p style={{ margin: 0 }}>
        {disabled ? "Upload disabled" : "Drop STL files here or click to browse"}
      </p>
      {multiple && (
        <p style={{ margin: "8px 0 0", fontSize: "0.75rem" }}>
          Batch mode: multiple files supported
        </p>
      )}
    </div>
  );
}
