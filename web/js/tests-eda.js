import { group, near, ok } from './tests-lib.js';
group('library', async () => { const { checkLibrary } = await import('./lib/parts.js'); const b = checkLibrary(); ok('Every symbol pin maps to exactly one set of pads', !b.length, b.join('; ')); });
const board = (id, load) => group(id, async () => {
  const { buildBoard } = await import('./eda/build.js'), { erc } = await import('./eda/check.js'); const b = await load(); const e = erc(b); ok('Electrical rules', !e.filter(x => x.sev === 'error').length, e.map(x => `${x.sev} ${x.msg}`).join(' | '));
  const t = performance.now(), log = [], r = buildBoard(b, s => { if (s.conflicts != null) log.push(`${s.conflicts}/${s.fails}${s.conflicts < 6 ? s.badNets : ''}`); });
  ok('All parts placed', !r.failed.length, `failed: ${r.failed}`); ok('Every net routed', !r.open.length, `${((performance.now() - t) / 1000).toFixed(1)} s; open: ${r.open}; ${log.join(' ')}`);
  const by = {}; for (const i of r.drc.issues) by[i.rule] = (by[i.rule] || 0) + 1; ok('Copper rules', !r.drc.issues.length, `${b.comps.length} parts, ${b.tracks.length} tracks, ${b.vias.length} vias; ${JSON.stringify(by)} ${r.drc.issues.slice(0, 16).map(i => `${i.rule}: ${i.msg} @${i.x.toFixed(1)},${i.y.toFixed(1)} ${i.layer} ${i.got.toFixed(3)}`).join(' | ')}`); (window.__b ||= {})[id] = { b, r };
  const { gerbers, proveGerbers } = await import('./eda/gerber.js'), files = gerbers(b, r.fills), pr = await proveGerbers(b, r.fills, files); for (const q of pr) ok(`Gerber ${q.layer} read back matches the design`, q.bad === 0 && q.samples > 1e4, `${q.bad} of ${q.samples} sample points differ`); window.__files = files;
});
board('fc', async () => (await import('./designs/fc.js')).flightController());
board('esc', async () => (await import('./designs/esc.js')).speedController());
// Quick look at the copper while developing: ?only=fc&draw=1
if (new URLSearchParams(location.search).get('draw')) setTimeout(async function go() {
  if (!window.__done) return setTimeout(go, 300); const { padShape } = await import('./eda/geom.js'), { boardPads } = await import('./core/model.js');
  for (const { b, r } of Object.values(window.__b || {})) for (const L of ['B', 'F']) { const S = 15, c = document.createElement('canvas'); c.width = b.w * S; c.height = b.h * S; c.style.margin = '4px'; const g = c.getContext('2d'); g.translate(c.width / 2, c.height / 2); g.scale(S, S); g.fillStyle = '#fff'; g.fillRect(-99, -99, 199, 199);
    for (const z of r.fills) if (z.layer === L) { g.beginPath(); for (const l of z.loops) { l.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.closePath(); } g.fillStyle = z.net === 'GND' ? '#ccd' : z.net === 'VBAT' ? '#f99' : z.net === 'PGND' ? '#9c9' : '#fc8'; g.fill('evenodd'); }
    g.lineCap = 'round'; for (const t of b.tracks) if (t.layer === L) { g.strokeStyle = '#c22'; g.lineWidth = t.w; g.beginPath(); g.moveTo(t.x1, t.y1); g.lineTo(t.x2, t.y2); g.stroke(); }
    for (const p of boardPads(b)) if (p.layer === L || p.layer === '*') { const s = padShape(p); g.beginPath(); s.c.forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q)); g.closePath(); g.strokeStyle = g.fillStyle = '#06a'; g.lineWidth = s.r * 2 || .001; g.lineJoin = 'round'; if (s.c.length === 1) { g.beginPath(); g.arc(p.x, p.y, s.r, 0, 7); g.fill(); } else { g.fill(); g.stroke(); } }
    for (const v of b.vias) { g.fillStyle = '#000'; g.beginPath(); g.arc(v.x, v.y, v.d / 2, 0, 7); g.fill(); } g.fillStyle = '#000'; g.font = '1px sans-serif'; for (const c of b.comps) if (c.side === L) g.fillText(c.ref, c.x - .5, c.y + .3); document.body.prepend(c); } scrollTo(0, 0);
}, 300);
