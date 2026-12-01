interface SectionHeadingProps {
  kicker: string;
  title: string;
  subtitle?: string;
  as?: "h1" | "h2" | "h3";
}

export function SectionHeading({
  kicker,
  title,
  subtitle,
  as: HeadingTag = "h2",
}: SectionHeadingProps) {
  return (
    <div className="border-b border-[#353B43] pb-5">
      <p className="font-mono text-xs uppercase tracking-[0.16em] text-[#E5B77C]">
        {kicker}
      </p>
      <HeadingTag className="mt-2 font-display text-3xl font-semibold leading-tight tracking-tight text-[#F1EEE8] sm:text-4xl">
        {title}
      </HeadingTag>
      {subtitle ? (
        <p className="mt-2.5 max-w-2xl font-heading text-sm leading-relaxed text-[#B1B6BF] sm:text-base">
          {subtitle}
        </p>
      ) : null}
    </div>
  );
}
