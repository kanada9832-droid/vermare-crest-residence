import { defineConfig } from 'astro/config';

const isGhPages = process.env.PUBLIC_GH_PAGES === 'true';

export default defineConfig({
  site: 'https://kanada9832-droid.github.io',
  base: isGhPages ? '/vermare-crest-residence/' : '/',
  output: 'static',
  build: {
    assets: '_astro',
  },
  vite: {
    build: {
      target: 'es2022',
    },
  },
});
