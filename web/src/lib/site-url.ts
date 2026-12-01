export function resolveSiteUrl(value: string | undefined): URL | undefined {
  const origin = value?.trim();
  if (!origin) return undefined;

  const url = URL.parse(origin);
  if (
    !url || url.protocol !== "https:" ||
    !/\.[a-z][a-z0-9-]*$/i.test(url.hostname) || url.hostname.endsWith(".localhost") ||
    url.username || url.password || url.pathname !== "/" || url.port || url.search || url.hash
  ) {
    throw new Error("NEXT_PUBLIC_SITE_URL debe ser el origen HTTPS del dominio público.");
  }
  return url;
}

export const siteUrl = resolveSiteUrl(process.env.NEXT_PUBLIC_SITE_URL);
