import { Component, Input } from '@angular/core';

/** Inline SVG icon set (24×24 line icons, inherit colour via currentColor). */
export const ICONS: Record<string, string> = {
  repeat: 'M17 2l4 4-4 4 M3 11v-1a4 4 0 014-4h14 M7 22l-4-4 4-4 M21 13v1a4 4 0 01-4 4H3',
  layers: 'M12 2l10 5-10 5L2 7l10-5z M2 12l10 5 10-5 M2 17l10 5 10-5',
  shield: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6l8-3z M9 12l2 2 4-4',
  laptop: 'M4 5h16v11H4z M2 19h20',
  kanban: 'M4 4h16v16H4z M9 4v16 M15 4v9',
  book: 'M4 5a2 2 0 012-2h13v16H6a2 2 0 00-2 2V5z M4 19a2 2 0 012-2h13',
  branch: 'M6 3v12 M18 9a3 3 0 100-6 3 3 0 000 6z M6 21a3 3 0 100-6 3 3 0 000 6z M18 9a9 9 0 01-9 9',
  terminal: 'M4 5h16v14H4z M8 10l3 2-3 2 M13 15h3',
  cursor: 'M5 3l14 7-6 2-2 6L5 3z',
  bot: 'M12 3v3 M6 8h12a2 2 0 012 2v7a2 2 0 01-2 2H6a2 2 0 01-2-2v-7a2 2 0 012-2z M9 13h.01 M15 13h.01 M9 17h6',
  package: 'M12 2l9 5v10l-9 5-9-5V7l9-5z M3 7l9 5 9-5 M12 12v10',
  wrench: 'M14.7 6.3a4 4 0 00-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 005.4-5.4l-2.6 2.6-2.4-.6-.6-2.4 2.6-2.6z',
  download: 'M12 3v12 M7 11l5 5 5-5 M4 21h16',
  check: 'M12 22a10 10 0 100-20 10 10 0 000 20z M8 12l3 3 5-6',
  lock: 'M6 11h12v10H6z M8 11V7a4 4 0 018 0v4',
  search: 'M11 19a8 8 0 100-16 8 8 0 000 16z M21 21l-5-5',
  file: 'M6 2h9l5 5v15H6z M14 2v6h6 M9 13h8 M9 17h8',
  flow: 'M4 4h6v6H4z M14 14h6v6h-6z M7 10v4a2 2 0 002 2h5',
  rocket: 'M5 15c-1.5 1.3-2 5-2 5s3.7-.5 5-2 M12 15l-3-3a22 22 0 012-4 12 12 0 019-5c0 3-1 7-5 11a22 22 0 01-4 2z M9 12H4s.5-3 2-4c1.5-.8 5 0 5 0 M12 15v5s3-.5 4-2c.8-1.5 0-5 0-5',
  users: 'M16 20v-2a4 4 0 00-4-4H7a4 4 0 00-4 4v2 M9.5 10a3.5 3.5 0 100-7 3.5 3.5 0 000 7z M21 20v-2a4 4 0 00-3-3.9 M16 3.1a3.5 3.5 0 010 6.8',
  chart: 'M4 20V10 M10 20V4 M16 20v-8 M22 20H2',
};

@Component({
  selector: 'app-icon',
  template: `<svg [attr.width]="size" [attr.height]="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path [attr.d]="d()"/></svg>`,
  styles: [`:host { display: inline-flex; line-height: 0 } svg { display: block }`],
})
export class IconComponent {
  @Input({ required: true }) name = '';
  @Input() size = 24;
  d = () => ICONS[this.name] ?? '';
}

/** Decorative network illustration: a central glyph with six connected agent nodes. */
@Component({
  selector: 'app-illustration',
  template: `
    <svg viewBox="0 0 280 240" class="ill" [class.dark]="onDark" aria-hidden="true" focusable="false">
      <circle cx="140" cy="120" r="104" class="ring"/><circle cx="140" cy="120" r="70" class="ring dashed"/>
      @for (n of nodes(); track $index) {
        <line [attr.x1]="140" [attr.y1]="120" [attr.x2]="n.x" [attr.y2]="n.y" class="edge"/>
        <circle [attr.cx]="n.x" [attr.cy]="n.y" r="24" class="node"/>
        <g [attr.transform]="'translate(' + (n.x - 11) + ' ' + (n.y - 11) + ') scale(.92)'" class="glyph"><path [attr.d]="d(n.g)"/></g>
      }
      <circle cx="140" cy="120" r="38" class="core"/>
      <g transform="translate(122 102) scale(1.5)" class="coreglyph"><path [attr.d]="d(center)"/></g>
    </svg>`,
  styles: [`
    :host { display: block } .ill { width: 100%; height: auto; max-width: 340px }
    .ring { fill: none; stroke: var(--c-brand); opacity: .14; stroke-width: 1.5 } .dashed { stroke-dasharray: 4 6 }
    .edge { stroke: var(--c-brand); opacity: .35; stroke-width: 1.5 } .node { fill: var(--c-surface); stroke: var(--c-brand); stroke-width: 1.8 }
    .glyph, .coreglyph { fill: none; stroke: var(--c-brand); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round } .core { fill: var(--c-brand) }
    .coreglyph { stroke: #fff; stroke-width: 1.6 }
    .dark .ring { stroke: #fff; opacity: .25 } .dark .edge { stroke: #fff; opacity: .5 } .dark .node { fill: rgba(255,255,255,.14); stroke: #fff }
    .dark .glyph { stroke: #fff } .dark .core { fill: #fff } .dark .coreglyph { stroke: #0058ab }`],
})
export class IllustrationComponent {
  @Input() center = 'bot';
  @Input() glyphs: string[] = ['file', 'layers', 'terminal', 'shield', 'rocket', 'chart'];
  @Input() onDark = false;
  d = (n: string) => ICONS[n] ?? '';
  nodes() {
    return this.glyphs.slice(0, 6).map((g, i) => {
      const a = (-90 + i * 60) * (Math.PI / 180);
      return { g, x: Math.round(140 + 98 * Math.cos(a)), y: Math.round(120 + 98 * Math.sin(a)) };
    });
  }
}
