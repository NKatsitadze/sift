import path from 'path';

import { defineConfig } from 'vitest/config';

export default defineConfig({
  resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
  test: { include: ['src/**/*.test.ts', 'tests/**/*.test.ts'], testTimeout: 20_000, hookTimeout: 40_000 },
});
