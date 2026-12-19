import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

export default defineConfig({
  base: '/app/',
  plugins: [react()],
  server: {
    proxy: Object.fromEntries(['/planner', '/looks', '/preview', '/jobs', '/files', '/media'].map(path =>
      [path, { target: 'http://127.0.0.1:8092', changeOrigin: true }]))
  },
  test: { environment: 'jsdom', restoreMocks: true }
});
