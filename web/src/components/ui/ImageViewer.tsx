"use client";

import Image from "next/image";
import { useId, useRef, useState } from "react";
import { ActionIcon } from "./ActionIcon";

interface ImageViewerProps {
  src: string;
  title: string;
  alt: string;
  download?: boolean;
  unoptimized?: boolean;
}

export function ImageViewer({ src, title, alt, download = false, unoptimized = false }: ImageViewerProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const closeButton = useRef<HTMLButtonElement>(null);
  const titleId = useId();
  const [open, setOpen] = useState(false);

  return (
    <div className="flex flex-wrap gap-2">
      <button
        ref={trigger}
        className="showcase-control"
        type="button"
        aria-haspopup="dialog"
        aria-label={`Ampliar ${title}`}
        onClick={() => {
          dialog.current?.showModal();
          setOpen(true);
          closeButton.current?.focus();
        }}
      >
        <ActionIcon name="expand" />
        Ampliar
      </button>
      {download && (
        <a className="showcase-control" href={src} download aria-label={`Descargar PNG original de ${title}`}>
          <ActionIcon name="download" />
          Descargar PNG original
        </a>
      )}
      <dialog
        ref={dialog}
        aria-labelledby={titleId}
        className="showcase-dialog"
        onClose={() => {
          setOpen(false);
          trigger.current?.focus();
        }}
      >
        <header className="flex flex-wrap items-start justify-between gap-3">
          <h2 id={titleId} className="min-w-0 font-display text-2xl font-semibold">{title}</h2>
          <button
            ref={closeButton}
            className="showcase-control"
            type="button"
            onClick={() => dialog.current?.close()}
          >
            Cerrar
          </button>
        </header>
        {open && (
          <div className="relative mt-3 h-[min(68dvh,850px)] bg-background">
            <Image src={src} alt={alt} fill sizes="(min-width: 1328px) 1198px, calc(94vw - 2rem)" loading="eager" unoptimized={unoptimized} className="object-contain" />
          </div>
        )}
        {download && (
          <div className="mt-3">
            <a href={src} download className="showcase-control"><ActionIcon name="download" /> Descargar PNG original</a>
          </div>
        )}
      </dialog>
    </div>
  );
}
