import type { Plugin } from 'vite'

// VitePress 1.6.4 adds hydration chunks by assigning new bundle entries.
// Rolldown requires emitFile instead. Keep VitePress's own static-node stripping
// and hash map logic; only adapt how its additional files reach the output.
// Remove this bridge when upgrading to a VitePress version using emitFile.
export function leanChunks(): Plugin {
  return {
    name: 'vitepress-lean-chunks',
    apply: 'build',
    configResolved(config) {
      const vitepress = config.plugins.find(plugin => plugin.name === 'vitepress')
      const generate = vitepress?.generateBundle
      if (!vitepress || typeof generate !== 'function') {
        throw new Error('Recheck the VitePress lean chunk compatibility bridge')
      }
      vitepress.generateBundle = async function (options, bundle, isWrite) {
        // Existing chunks retain their references, so upstream code edits still
        // reach Rolldown. New entries are collected without assigning its proxy.
        const output = { ...bundle }
        await generate.call(this, options, output, isWrite)
        for (const [key, file] of Object.entries(output)) {
          if (key in bundle) continue
          if (file.type !== 'chunk' || !file.fileName.endsWith('.lean.js')) {
            this.error(`Unexpected VitePress output: ${file.fileName}`)
          }
          this.emitFile({ type: 'asset', fileName: file.fileName, source: file.code })
        }
      }
    },
  }
}
