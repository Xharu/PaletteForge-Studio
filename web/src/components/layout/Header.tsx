"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Container } from "@/components/ui/Container";
import { EXTERNAL_URLS, NAV_LINKS } from "@/lib/tokens";

export function Header() {
  const [menuOpen, setMenuOpen] = useState(false);
  const menuButton = useRef<HTMLButtonElement>(null);

  function closeMenu() {
    setMenuOpen(false);
    menuButton.current?.focus();
  }

  return (
    <header
      className="sticky top-0 z-40 border-b border-[#353B43] bg-[#101214]/95"
      onBlur={(event) => {
        if (menuOpen && !event.currentTarget.contains(event.relatedTarget)) setMenuOpen(false);
      }}
      onKeyDown={(event) => {
        if (menuOpen && event.key === "Escape" && menuButton.current?.getClientRects().length) {
          event.preventDefault();
          closeMenu();
        }
      }}
    >
      <Container className="flex h-16 items-center justify-between gap-4">
        <Link
          href="/"
          className="group flex min-h-11 items-center gap-2.5 rounded-[4px] py-1 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#E5B77C]"
        >
          <span className="font-display text-xl font-semibold tracking-tight text-[#F1EEE8] transition-colors group-hover:text-[#E5B77C] motion-reduce:transition-none">
            Palette Forge
          </span>
          <span className="font-mono text-[11px] uppercase tracking-[0.18em] text-[#E5B77C]">
            Studio
          </span>
        </Link>

        <nav
          aria-label="Navegación principal"
          className="hidden items-center gap-5 lg:flex"
        >
          {NAV_LINKS.map((item) =>
            item.external ? (
              <a
                key={item.label}
                href={item.href}
                target="_blank"
                rel="noopener noreferrer"
                className="rounded-[4px] px-1 py-1 font-heading text-sm text-[#B1B6BF] transition-colors hover:text-[#F1EEE8] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E5B77C] motion-reduce:transition-none"
              >
                {item.label}
              </a>
            ) : (
              <a
                key={item.label}
                href={item.href}
                className="rounded-[4px] px-1 py-1 font-heading text-sm text-[#B1B6BF] transition-colors hover:text-[#F1EEE8] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E5B77C] motion-reduce:transition-none"
              >
                {item.label}
              </a>
            )
          )}
        </nav>

        <div className="flex items-center gap-3">
          <div className="hidden sm:block">
            <Button
              href={EXTERNAL_URLS.studio}
              external
              variant="primary"
              size="sm"
            >
              Launch Studio
            </Button>
          </div>

          <button
            ref={menuButton}
            type="button"
            onClick={() => setMenuOpen((prev) => !prev)}
            aria-expanded={menuOpen}
            aria-controls="mobile-nav"
            aria-label={menuOpen ? "Cerrar menú" : "Abrir menú"}
            className="inline-flex min-h-11 items-center justify-center rounded-[4px] border border-[#353B43] bg-[#191C20] px-3 py-2 font-mono text-xs uppercase tracking-wider text-[#F1EEE8] hover:border-[#E5B77C] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E5B77C] lg:hidden"
          >
            {menuOpen ? "Cerrar" : "Menú"}
          </button>
        </div>
      </Container>

      <nav
        id="mobile-nav"
        aria-label="Navegación móvil"
        hidden={!menuOpen}
        className="max-h-[60dvh] overflow-y-auto overscroll-contain border-t border-[#353B43] bg-[#191C20] lg:hidden"
      >
        <Container className="flex flex-col gap-2 py-4">
          {NAV_LINKS.map((item) => (
            <a
              key={item.label}
              href={item.href}
              target={item.external ? "_blank" : undefined}
              rel={item.external ? "noopener noreferrer" : undefined}
              onClick={closeMenu}
              className="flex min-h-11 items-center rounded-[4px] px-2 py-2 font-heading text-sm text-[#F1EEE8] hover:bg-[#24282D] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E5B77C]"
            >
              {item.label}
            </a>
          ))}
          <div className="pt-2 sm:hidden">
            <Button
              href={EXTERNAL_URLS.studio}
              external
              variant="primary"
              size="sm"
              className="w-full"
            >
              Launch Studio
            </Button>
          </div>
        </Container>
      </nav>
    </header>
  );
}
