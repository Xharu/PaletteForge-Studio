const paths = {
  copy: "M6 11V4h7 M9 7h7v9H9z",
  expand: "M8 4H4v4m8-4h4v4M4 12v4h4m8-4v4h-4",
  download: "M10 3v9m-3-3 3 3 3-3M4 13v3h12v-3",
} as const;

export function ActionIcon({ name }: { name: keyof typeof paths }) {
  return (
    <svg aria-hidden="true" className="size-4 shrink-0" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <path d={paths[name]} />
    </svg>
  );
}
