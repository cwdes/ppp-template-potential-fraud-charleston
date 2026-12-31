import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

// Built files go to /assets/ppp/ on the site. Fixed names, because the page that loads them is
// written by hand and Cloudflare revalidates them on every visit.
export default defineConfig({
  base: '/assets/ppp/',
  plugins: [react()],
  build: {
    rolldownOptions: {
      input: 'src/main.tsx',
      output: { entryFileNames: 'app.js', chunkFileNames: '[name].js', assetFileNames: 'app[extname]' },
    },
  },
  test: { environment: 'jsdom', include: ['src/**/*.test.{ts,tsx}'] },
});
