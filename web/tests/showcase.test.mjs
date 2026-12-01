import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { CURATED_ARTWORKS } from "../src/data/curated-artworks.ts";
import { evaluateContrast } from "../src/lib/contrast.ts";
import { formatShare, paletteCSS, paletteJSON, sharePercentage } from "../src/lib/palette-export.ts";
import { resolveSiteUrl } from "../src/lib/site-url.ts";

const black = [0, 0, 0];
const white = [255, 255, 255];

test("black and white yield a contrast of 21:1", () => {
  assert.deepEqual(evaluateContrast(black, white), { ratio: 21, aa: true, aaa: true });
});

test("identical colors yield a contrast of 1:1", () => {
  assert.deepEqual(evaluateContrast(white, white), { ratio: 1, aa: false, aaa: false });
});

test("contrast is symmetric for all curated palette pairs", () => {
  for (const { palette } of CURATED_ARTWORKS) {
    for (const first of palette) {
      for (const second of palette) {
        assert.deepEqual(evaluateContrast(first.rgb, second.rgb), evaluateContrast(second.rgb, first.rgb));
      }
    }
  }
});

test("AA and AAA use the raw ratio near their thresholds", () => {
  const belowAA = evaluateContrast(white, [119, 119, 119]);
  const aboveAA = evaluateContrast(white, [118, 118, 118]);
  assert.equal(belowAA.ratio.toFixed(1), "4.5");
  assert.equal(belowAA.aa, false);
  assert.equal(aboveAA.aa, true);
  assert.equal(aboveAA.aaa, false);

  const belowAAA = evaluateContrast(black, [148, 148, 148]);
  const aboveAAA = evaluateContrast(black, [149, 149, 149]);
  assert.equal(belowAAA.ratio.toFixed(1), "6.9");
  assert.equal(belowAAA.aaa, false);
  assert.equal(aboveAAA.aaa, true);
});

const sourcePalettes = JSON.parse(readFileSync(new URL("../../data/palettes.json", import.meta.url), "utf8"));

test("all three curated palettes match their source records exactly", () => {
  assert.deepEqual(CURATED_ARTWORKS.map(({ variant }) => variant), ["NOCTURNE", "ATLAS", "ORBIT"]);
  for (const { id, palette, roles } of CURATED_ARTWORKS) {
    assert.deepEqual({ id, palette, roles }, sourcePalettes.find((record) => record.id === id));
    assert.equal(palette.length, 5);
    assert.equal(new Set(palette.map(({ hex }) => hex)).size, 5);
    const dark = palette.find(({ hex }) => hex === roles.dark);
    const light = palette.find(({ hex }) => hex === roles.light);
    assert.equal(evaluateContrast(dark.rgb, light.rgb).aa, true);
  }
});

test("JSON export preserves the palette, roles, and artwork attribution", () => {
  for (const artwork of CURATED_ARTWORKS) {
    assert.deepEqual(JSON.parse(paletteJSON(artwork)), {
      id: artwork.id,
      accession_number: artwork.accessionNumber,
      title: artwork.title,
      artist: artwork.artist,
      creation_date_earliest: artwork.year,
      department: artwork.department,
      culture: artwork.culture,
      license: "CC0",
      palette: artwork.palette,
      roles: artwork.roles,
    });
  }
});

test("CSS export contains five exact colors, percentage shares, and semantic roles", () => {
  for (const artwork of CURATED_ARTWORKS) {
    const css = paletteCSS(artwork);
    assert.ok(css.startsWith(":root {\n") && css.endsWith("\n}"));
    const declarations = Object.fromEntries([...css.matchAll(/(--[\w-]+): ([^;]+);/g)].map((match) => match.slice(1)));
    assert.equal(Object.keys(declarations).length, 13);
    for (const [index, { hex, share }] of artwork.palette.entries()) {
      assert.equal(declarations[`--palette-${index + 1}`], hex);
      const percentage = declarations[`--palette-${index + 1}-share`];
      assert.match(percentage, /^\d+(?:\.\d{1,6})?%$/);
      assert.equal(Number((Number.parseFloat(percentage) / 100).toFixed(8)), share);
    }
    for (const [role, hex] of Object.entries(artwork.roles)) {
      assert.equal(declarations[`--palette-${role}`], hex);
    }
  }
  assert.equal(sharePercentage(0.66516393), "66.516393%");
  assert.equal(sharePercentage(0.06), "6%");
});

test("Spanish percentage labels round to at most two decimals without changing exports", () => {
  assert.equal(formatShare(0.66516393).replace(/\s/g, ""), "66,52%");
  assert.equal(formatShare(0.06).replace(/\s/g, ""), "6%");
  assert.equal(sharePercentage(0.66516393), "66.516393%");
});

test("production metadata uses an explicit public HTTPS origin", () => {
  assert.equal(resolveSiteUrl(undefined), undefined);
  assert.equal(resolveSiteUrl("  "), undefined);
  assert.equal(resolveSiteUrl(" https://studio.example.com ")?.href, "https://studio.example.com/");
  for (const value of ["studio.example.com", "https://localhost", "https://127.0.0.1", "http://studio.example.com", "https://studio.example.com/path", "https://studio.example.com/?test", "https://user:secret@studio.example.com/"]) {
    assert.throws(() => resolveSiteUrl(value), /NEXT_PUBLIC_SITE_URL/);
  }
});
