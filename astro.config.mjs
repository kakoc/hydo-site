// @ts-check
import { defineConfig } from "astro/config";
import sitemap from "@astrojs/sitemap";

export default defineConfig({
  site: "https://hydo.io",
  output: "static",
  trailingSlash: "always",
  integrations: [sitemap()],
  build: {
    // Each page carries its own CSS, as the approved draft did.
    inlineStylesheets: "always",
  },
  markdown: {
    // Code blocks in posts look like the home page's: plain text on the code background.
    syntaxHighlight: false,
  },
  devToolbar: { enabled: false },
});
