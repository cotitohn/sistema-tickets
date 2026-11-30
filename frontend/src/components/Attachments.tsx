import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

import { texts } from "../content/texts";
import type { AttachmentRead } from "../types/attachment";
import { Button } from "./Button";
import { Field } from "./Field";

const MIN_ZOOM = 1;
const MAX_ZOOM = 3;
const ZOOM_STEP = 0.25;

function imageUrl(ticketId: number, attachmentId: number): string {
  return `/api/v1/tickets/${ticketId}/attachments/${attachmentId}`;
}

function nextZoom(current: number, delta: number): number {
  const stepped = Math.round((current + delta) * 100) / 100;
  return Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, stepped));
}

function ImageLightbox({
  ticketId,
  item,
  onClose,
}: {
  ticketId: number;
  item: AttachmentRead;
  onClose: () => void;
}) {
  const [zoom, setZoom] = useState(MIN_ZOOM);

  useEffect(() => {
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      }
      if (event.key === "+" || event.key === "=") {
        setZoom((current) => nextZoom(current, ZOOM_STEP));
      }
      if (event.key === "-" || event.key === "_") {
        setZoom((current) => nextZoom(current, -ZOOM_STEP));
      }
    }
    document.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = previous;
      document.removeEventListener("keydown", onKey);
    };
  }, [onClose]);

  const fitted = zoom === MIN_ZOOM;

  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      aria-label={item.nombre_original}
      className="fixed inset-0 z-[80] flex flex-col bg-[#04101f]/85 backdrop-blur-md"
    >
      <div className="flex items-center justify-between gap-3 px-4 py-3">
        <p className="min-w-0 truncate text-sm text-cyan-50/80">
          {item.nombre_original}
        </p>
        <div className="flex shrink-0 items-center gap-2">
          <Button
            variant="ghost"
            aria-label={texts.attachments.zoomOut}
            disabled={zoom <= MIN_ZOOM}
            onClick={() => setZoom((current) => nextZoom(current, -ZOOM_STEP))}
          >
            −
          </Button>
          <Button
            variant="ghost"
            aria-label={texts.attachments.zoomReset}
            onClick={() => setZoom(MIN_ZOOM)}
          >
            {Math.round(zoom * 100)}%
          </Button>
          <Button
            variant="ghost"
            aria-label={texts.attachments.zoomIn}
            disabled={zoom >= MAX_ZOOM}
            onClick={() => setZoom((current) => nextZoom(current, ZOOM_STEP))}
          >
            +
          </Button>
          <Button variant="ghost" onClick={onClose}>
            {texts.attachments.close}
          </Button>
        </div>
      </div>
      <div
        className="min-h-0 flex-1 overflow-auto p-4"
        onClick={(event) => {
          if (event.target === event.currentTarget) {
            onClose();
          }
        }}
      >
        <img
          src={imageUrl(ticketId, item.id)}
          alt={item.nombre_original}
          className="mx-auto block rounded-2xl object-contain shadow-2xl"
          style={
            fitted
              ? { maxWidth: "92vw", maxHeight: "82vh" }
              : {
                  width: `${Math.round(zoom * 92)}vw`,
                  maxWidth: "none",
                  height: "auto",
                }
          }
        />
      </div>
    </div>,
    document.body,
  );
}

export function AttachmentGallery({
  ticketId,
  items,
}: {
  ticketId: number;
  items: readonly AttachmentRead[];
}) {
  const [selected, setSelected] = useState<AttachmentRead | null>(null);

  if (items.length === 0) {
    return null;
  }
  return (
    <>
      <ul className="mt-3 flex flex-col gap-3">
        {items.map((item) => (
          <li key={item.id}>
            <button
              type="button"
              className="block w-fit cursor-zoom-in rounded-2xl focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cyan-200"
              aria-label={`${texts.attachments.open}: ${item.nombre_original}`}
              onClick={() => setSelected(item)}
            >
              <img
                src={imageUrl(ticketId, item.id)}
                alt=""
                className="max-h-64 max-w-full rounded-2xl object-contain"
              />
            </button>
          </li>
        ))}
      </ul>
      {selected ? (
        <ImageLightbox
          ticketId={ticketId}
          item={selected}
          onClose={() => setSelected(null)}
        />
      ) : null}
    </>
  );
}

export function ImagePicker({
  id,
  files,
  error,
  onChange,
}: {
  id: string;
  files: readonly File[];
  error?: string;
  onChange: (files: File[]) => void;
}) {
  return (
    <Field id={id} label={texts.attachments.label} error={error}>
      <input
        id={id}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        multiple
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${id}-error` : undefined}
        className={`field px-4 py-3 ${error ? "border-rose-300/70" : ""}`}
        onChange={(event) => onChange(Array.from(event.target.files ?? []))}
      />
      <p className="text-xs text-cyan-50/70">{texts.attachments.hint}</p>
      {files.length > 0 ? (
        <ul className="text-sm text-cyan-50/80">
          {files.map((file, index) => (
            <li key={`${file.name}-${file.size}-${index}`}>{file.name}</li>
          ))}
        </ul>
      ) : null}
    </Field>
  );
}
