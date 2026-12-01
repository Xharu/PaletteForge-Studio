import type { PaletteSwatch } from "@/data/curated-artworks";

interface ColorSwatchProps {
  swatch: PaletteSwatch;
  roleLabel?: string;
}

export function ColorSwatch({ swatch, roleLabel }: ColorSwatchProps) {
  const percentage = (swatch.share * 100).toFixed(1);
  const rgbText = `${swatch.rgb[0]}, ${swatch.rgb[1]}, ${swatch.rgb[2]}`;

  return (
    <div className="flex flex-col rounded-[4px] border border-[#353B43] bg-[#191C20] p-2.5">
      <div
        className="h-12 w-full rounded-[2px] border border-[#353B43]"
        style={{ backgroundColor: swatch.hex }}
        aria-label={`Muestra cromática ${swatch.hex}`}
      />
      <div className="mt-2.5 flex items-baseline justify-between gap-2">
        <span className="font-mono text-xs font-semibold text-[#F1EEE8]">
          {swatch.hex}
        </span>
        <span className="font-mono text-[11px] text-[#B1B6BF]">
          {percentage}%
        </span>
      </div>
      <span className="mt-0.5 font-mono text-[10px] text-[#B1B6BF]">
        RGB ({rgbText})
      </span>
      {roleLabel ? (
        <span className="mt-1.5 inline-block w-fit rounded-[2px] border border-[#353B43] bg-[#101214] px-1.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-[#E5B77C]">
          {roleLabel}
        </span>
      ) : null}
    </div>
  );
}
