import StyleDictionary from "style-dictionary";

// Apple's iOS 26 kit tokens (DTCG, exported from Figma by Kevin) built
// to CSS custom properties, one file per appearance. Kit/Mode tokens
// (Liquid Glass, Sheet) are mode-independent and land in both files.
// Figma's DTCG color $values are objects ({hex, alpha, components});
// the transform below serializes them to CSS hex/rgba.
StyleDictionary.registerTransform({
  name: "apple/color-to-css",
  type: "value",
  filter: (token) => token.$type === "color",
  transform: (token) => {
    const v = token.$value;
    if (!v || typeof v !== "object" || !v.hex) return v;
    const a = typeof v.alpha === "number" ? v.alpha : 1;
    if (a >= 0.999) return v.hex.toLowerCase();
    const n = parseInt(v.hex.slice(1), 16);
    return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${Math.round(a * 1000) / 1000})`;
  },
});

const theme = (mode, selector) => ({
  source: [`src/colors-${mode}.tokens.json`, "src/kit-mode.tokens.json"],
  platforms: {
    css: {
      transforms: ["attribute/cti", "name/kebab", "apple/color-to-css"],
      prefix: "apple",
      buildPath: "../docs/",
      files: [{
        destination: `tokens-${mode}.css`,
        format: "css/variables",
        options: { selector, outputReferences: true },
      }],
    },
  },
});
const sdDark = new StyleDictionary(theme("dark", 'html[data-theme="dark"]'));
const sdLight = new StyleDictionary(theme("light", 'html[data-theme="light"]'));
await sdDark.buildAllPlatforms();
await sdLight.buildAllPlatforms();
console.log("tokens built");
