import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  assetsInclude: ['**/*.glb'],
  build: { chunkSizeWarningLimit: 800 },
  server: { fs: { allow: ['..'] } }, // the PDF is outside this folder, in drawings/
  preview: { allowedHosts: true }, // `npm start` may be looked at under another name
})
