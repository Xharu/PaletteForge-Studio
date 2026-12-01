type RGB = readonly [number, number, number];

function linearize(channel: number): number {
  const srgb = channel / 255;
  return srgb <= 0.04045 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
}

export function relativeLuminance([red, green, blue]: RGB): number {
  return 0.2126 * linearize(red) + 0.7152 * linearize(green) + 0.0722 * linearize(blue);
}

export function evaluateContrast(background: RGB, text: RGB) {
  const a = relativeLuminance(background);
  const b = relativeLuminance(text);
  const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  return { ratio, aa: ratio >= 4.5, aaa: ratio >= 7 };
}
