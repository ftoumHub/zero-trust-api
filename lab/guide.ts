import { cpSync, mkdirSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import type { Locator, Page } from '@playwright/test'

const OUT = '/docs'

/** Construit docs/LAB.md au fil du parcours : le guide décrit donc toujours ce qui a réellement été exécuté. */
export class Guide {
  private readonly parts: string[] = []
  private count = 0

  constructor(intro: string) {
    this.parts.push(intro.trim())
    mkdirSync(`${OUT}/images`, { recursive: true })
  }

  text(markdown: string) {
    this.parts.push(markdown.trim())
  }

  /** Capture l'écran en encadrant éventuellement les éléments dont parle la légende. */
  async shot(page: Page, name: string, caption: string, ...highlights: Locator[]) {
    const file = `${String(++this.count).padStart(2, '0')}-${name}.png`
    for (const target of highlights) {
      await target.evaluate((e) => {
        e.scrollIntoView({ block: 'center' }) // hors des barres fixes de Keycloak
        ;(e as HTMLElement).style.outline = '3px solid #e0301e'
        ;(e as HTMLElement).style.outlineOffset = e.tagName === 'TR' ? '-3px' : '3px'
      })
    }
    await page.screenshot({ path: `/tmp/shots/${file}`, animations: 'disabled' })
    for (const target of highlights) {
      await target.evaluate((e) => ((e as HTMLElement).style.outline = ''))
    }
    this.parts.push(`![${caption}](images/${file})`, `*${caption}*`)
  }

  /** N'est appelé qu'en cas de succès : un parcours en échec laisse le guide précédent intact. */
  write() {
    for (const f of readdirSync(`${OUT}/images`).filter((f) => /^\d\d-.*\.png$/.test(f))) rmSync(`${OUT}/images/${f}`)
    cpSync('/tmp/shots', `${OUT}/images`, { recursive: true })
    writeFileSync(`${OUT}/LAB.md`, this.parts.join('\n\n') + '\n')
  }
}
