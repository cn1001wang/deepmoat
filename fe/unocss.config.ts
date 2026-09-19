import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'

// Keep optional repository SVG collections without importing an undeclared
// transitive dependency. Unknown names return undefined to the icon preset.
function FileSystemIconLoader(directory: string, transform: (svg: string) => string) {
  return async (name: string) => {
    if (!/^[a-zA-Z0-9_-]+$/.test(name)) return undefined
    try { return transform(await readFile(resolve(directory, `${name}.svg`), 'utf8')) }
    catch { return undefined }
  }
}
import {
  defineConfig,
  presetIcons,
  presetAttributify,
  presetTypography,
  presetWind3,
  transformerDirectives,
  transformerVariantGroup,
} from 'unocss'
import presetChinese from 'unocss-preset-chinese'
import presetEase from 'unocss-preset-ease'

export default defineConfig({
  safelist: [
    'py-16px',
    'pb-16px',
  ],
  presets: [
    presetWind3(),
    presetAttributify(),
    presetChinese(),
    presetEase(),
    presetTypography(),
    presetIcons({
      // scale: 1.2,
      warn: true,
      extraProperties: {
        display: 'inline-block',
      },
      collections: {
        light: FileSystemIconLoader(
          './src/assets/icons/svg/light',
          svg => svg.replace(/#000/g, 'currentColor'),
        ),
        dark: FileSystemIconLoader(
          './src/assets/icons/svg/dark',
          svg => svg.replace(/#000/g, 'currentColor'),
        ),
      },
      customizations: {
        iconCustomizer(collection, icon, props) {
          if (collection === 'light' || collection === 'dark') {
            props.width = '1em'
            props.height = '1em'
          }
        },
      },
    }),
  ],
  shortcuts: [
    ['flex-center', 'flex items-center justify-center'],
    ['flex-between', 'flex items-center justify-between'],
    ['flex-end', 'flex items-end justify-between'],
  ],
  transformers: [transformerDirectives(), transformerVariantGroup()],
})
