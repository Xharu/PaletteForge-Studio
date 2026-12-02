import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { CURATED_ARTWORKS } from "../src/data/curated-artworks.ts";
import { REFERENCE_EXAMPLES, REFERENCE_LEVELS, referenceImage } from "../src/data/reference-examples.ts";
import { getGameProducts, getKitDownload } from "../src/data/showcase-assets.ts";
import { evaluateContrast } from "../src/lib/contrast.ts";
import { formatShare, paletteCSS, paletteJSON, sharePercentage } from "../src/lib/palette-export.ts";
import { referenceStudioLaunch, resolveSiteUrl } from "../src/lib/site-url.ts";
import { EXTERNAL_URLS, NAV_LINKS } from "../src/lib/tokens.ts";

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
  assert.deepEqual(CURATED_ARTWORKS.slice(0, 3).map(({ variant }) => variant), ["NOCTURNE", "ATLAS", "ORBIT"]);
  for (const { id, palette, roles } of CURATED_ARTWORKS) {
    assert.deepEqual({ id, palette, roles }, sourcePalettes.find((record) => record.id === id));
    assert.equal(palette.length, 5);
    assert.equal(new Set(palette.map(({ hex }) => hex)).size, 5);
    const dark = palette.find(({ hex }) => hex === roles.dark);
    const light = palette.find(({ hex }) => hex === roles.light);
    assert.equal(evaluateContrast(dark.rgb, light.rgb).aa, true);
  }
});

const file = (path) => readFileSync(new URL(path, import.meta.url));
const publicFile = (path) => file(`../public${path}`);
const newlyCurated = CURATED_ARTWORKS.slice(3);

function pngMetadata(buf) {
  let dpi;
  for (let i = 8; i + 12 <= buf.length;) {
    const length = buf.readUInt32BE(i);
    if (buf.toString("ascii", i + 4, i + 8) === "pHYs" && buf[i + 16] === 1) {
      dpi = [buf.readUInt32BE(i + 8), buf.readUInt32BE(i + 12)].map((dots) => dots * 0.0254);
      break;
    }
    i += length + 12;
  }
  assert.equal(buf.subarray(0, 8).toString("hex"), "89504e470d0a1a0a");
  return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20), type: buf[25], dpi };
}

test("the five selectors have distinct collection IDs and the two additions match approved attribution", () => {
  assert.deepEqual(CURATED_ARTWORKS.map(({ variant }) => variant), ["NOCTURNE", "ATLAS", "ORBIT", "SYNAPSE", "ELYSIUM"]);
  assert.deepEqual(newlyCurated.map(({ id }) => id), [149112, 106088]);
  for (const art of newlyCurated) {
    const credits = JSON.parse(file(`../../outputs/reference_studio/10E.2/${art.variant.toLowerCase()}/credits.json`));
    assert.deepEqual(JSON.parse(paletteJSON(art)), {
      id: credits.id,
      title: credits.title,
      artist: credits.artist,
      accession_number: credits.accession_number,
      creation_date_earliest: credits.creation_date_earliest,
      department: credits.department,
      culture: credits.culture,
      license: credits.license,
      palette: art.palette,
      roles: art.roles,
    });
  }
});

test("every collection resolves distinct products with the displayed dimensions and transparency", () => {
  const paths = new Set();
  for (const art of CURATED_ARTWORKS) {
    const products = getGameProducts(art);
    assert.deepEqual(products.map(({ label }) => label), ["Title Screen", "HUD", "Inventory Card", "Loading Screen", "Component Atlas"]);
    for (const { src, width, height, mode } of products) {
      assert.ok(src.includes(String(art.id)) && !paths.has(src));
      paths.add(src);
      const image = pngMetadata(publicFile(src));
      assert.deepEqual([image.width, image.height, image.type], [width, height, mode === "RGBA" ? 6 : 2]);
    }
    const print = pngMetadata(publicFile(art.images.printPoster));
    assert.deepEqual([print.width, print.height], [2480, 3508]);
    assert.ok(print.dpi.every((dpi) => Math.abs(dpi - 300) < 0.01));
    assert.equal(publicFile(getKitDownload(art)).subarray(0, 4).toString("hex"), "504b0304");
  }
});

test("the two new collections use the original approved bytes including PNG, JPG and ZIP", () => {
  for (const art of newlyCurated) {
    const folder = `../../outputs/reference_studio/10E.2/${art.variant.toLowerCase()}/`;
    assert.deepEqual(publicFile(art.images.painting), file(`../../cache/${art.id}.jpg`));
    const originals = ["title.png", "hud.png", "card.png", "loading.png", "components.png", "poster.png", "print-a4.png", "kit.zip"];
    const urls = [...getGameProducts(art).map(({ src }) => src), art.images.poster, art.images.printPoster, getKitDownload(art)];
    for (const [index, url] of urls.entries()) assert.deepEqual(publicFile(url), file(folder + originals[index]));
  }
});

test("Grid and Curves expose each ABC output from the real adaptive engine", () => {
  const outcome = JSON.parse(file("../../outputs/reference_studio/10E.4.2/metrics/auto-before-after.json"));
  const manifests = JSON.parse(file("../../outputs/reference_studio/10E.4.2/metrics/parameters-and-strategies.json"));
  assert.deepEqual(REFERENCE_EXAMPLES.map(({ id }) => id), ["grid", "curves"]);
  assert.deepEqual(REFERENCE_LEVELS.map(({ id }) => id), ["A", "B", "C"]);
  for (const example of REFERENCE_EXAMPLES) {
    assert.deepEqual(example.palette, outcome[example.id].palette);
    assert.deepEqual(publicFile(referenceImage(example.id)), file(`../../outputs/reference_studio/10E.3/references/${example.id}.png`));
    for (const level of REFERENCE_LEVELS) {
      const original = `${example.id}/${level.id}-title.png`;
      assert.deepEqual(publicFile(example.outputs[level.id].src), file(`../../outputs/reference_studio/10E.4.2/${original}`));
      assert.equal(example.theme, manifests[original].theme);
      assert.equal(manifests[original].composition.strategy, level.id === "C" ? {
        grid: "lateral-telemetry", curves: "organic-asymmetry",
      }[example.id] : "historical-structure");
    }
  }
});

test("Reference Studio launch requires an explicit flag and uses the public Studio root", () => {
  const studio = "https://paletteforge-studio.streamlit.app/";
  for (const value of [undefined, "", "false", "1", "TRUE"]) {
    assert.equal(referenceStudioLaunch(value, studio), undefined);
  }
  assert.equal(referenceStudioLaunch("true", studio), studio);
  for (const value of ["http://localhost:8501", "https://app.localhost", "https://127.0.0.1", studio + "?page=reference"]) {
    assert.equal(referenceStudioLaunch("true", value), undefined);
  }
  assert.ok(Object.values(EXTERNAL_URLS).every((url) => /^https:\/\//.test(url) && !/localhost|127\.0\.0\.1/.test(url)));
  assert.ok(NAV_LINKS.some(({ href }) => href === "#reference-studio"));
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
