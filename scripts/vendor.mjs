// Copies third-party front-end assets into costra/static so the Flask app
// runs with no CDN and no Node at runtime. Re-run after changing ICONS.
import { copyFileSync, mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';

const root = new URL('../', import.meta.url).pathname;
const nm = `${root}node_modules`;
const st = `${root}costra/static`;

// Lucide icons used anywhere in the templates (one icon set only).
export const ICONS = [
  'layout-dashboard', 'calculator', 'file-chart-column', 'sliders-horizontal', 'chart-scatter', 'history',
  'plus', 'search', 'sun', 'moon', 'menu', 'x', 'chevron-down', 'chevron-right', 'arrow-up-right',
  'arrow-down-right', 'trending-up', 'trending-down', 'circle-check', 'triangle-alert', 'octagon-alert',
  'circle-alert', 'wallet', 'indian-rupee', 'percent', 'table-2', 'chart-line', 'info', 'refresh-cw',
  'download', 'funnel', 'folder-open', 'calendar', 'ellipsis', 'minus', 'shield-alert', 'target',
  'arrow-right', 'filter-x', 'circle-help', 'pencil', 'arrow-left', 'check', 'chevron-left',
  'lightbulb', 'loader-circle', 'rotate-ccw', 'clock', 'users', 'layers', 'code', 'printer',
  'file-down', 'arrow-up-down', 'arrow-up', 'arrow-down', 'badge-check', 'piggy-bank', 'gauge', 'list-checks',
];

mkdirSync(`${st}/vendor`, { recursive: true });
mkdirSync(`${st}/fonts`, { recursive: true });
mkdirSync(`${st}/icons`, { recursive: true });

copyFileSync(`${nm}/chart.js/dist/chart.umd.min.js`, `${st}/vendor/chart.umd.min.js`);

for (const w of [400, 500, 600]) {
  for (const subset of ['latin', 'latin-ext']) {
    const f = `fira-sans-${subset}-${w}-normal.woff2`;
    copyFileSync(`${nm}/@fontsource/fira-sans/files/${f}`, `${st}/fonts/${f}`);
  }
}
copyFileSync(`${nm}/@fontsource/fira-code/files/fira-code-latin-500-normal.woff2`, `${st}/fonts/fira-code-latin-500-normal.woff2`);

const symbols = ICONS.map((name) => {
  const path = `${nm}/lucide-static/icons/${name}.svg`;
  if (!existsSync(path)) throw new Error(`Unknown Lucide icon: ${name}`);
  const svg = readFileSync(path, 'utf8');
  const inner = svg.replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '').trim();
  return `<symbol id="${name}" viewBox="0 0 24 24">${inner}</symbol>`;
});
writeFileSync(`${st}/icons/lucide-sprite.svg`,
  `<svg xmlns="http://www.w3.org/2000/svg" style="display:none">\n${symbols.join('\n')}\n</svg>\n`);

console.log(`Vendored Chart.js, fonts and ${ICONS.length} Lucide icons.`);
