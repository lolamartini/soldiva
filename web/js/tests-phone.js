/* Phones: the picture fits a narrow window, and fingers never change a design by accident. */
import { group, ok, near } from './tests-lib.js';
group('phone', async () => {
  const { Orbit } = await import('./core/gl.js'), U = await import('./core/ui.js'), St = await import('./core/store.js'), D = await import('./designs/index.js'), { views } = await import('./views/cams.js'), S = St.S;
  const cv = document.createElement('canvas'), o = new Orbit(cv, { dist: 1 }), half = a => 1 / o.cam(a).proj[0]; /* tangent of half the width seen */
  near('A narrow window shows as much across as a 5:4 one', half(0.6), half(1.25), 1e-6); ok('A wide window is left alone', Math.abs(o.cam(1.6).proj[5] - o.cam(2).proj[5]) < 1e-9 && half(2) > half(1.3));
  /* A slider under a scrolling thumb. */
  const log = [], sl = U.slider({ label: 'Test', min: 0, max: 10, value: 4, on: v => log.push(v), onend: v => log.push('end ' + v) }), ev = (t, k) => sl.input.dispatchEvent(new PointerEvent(t, { pointerType: k }));
  ev('pointerdown', 'touch'); sl.input.value = 9; sl.input.dispatchEvent(new Event('input')); ev('pointercancel', 'touch'); ok('A slider touched while scrolling goes back, and says so', +sl.input.value === 4 && log.join() === '9,4,end 4', log.join());
  ev('pointerdown', 'touch'); sl.input.value = 7; sl.input.dispatchEvent(new Event('input')); ok('A slider moved on purpose keeps its value', +sl.input.value === 7);
  /* The boards and the schematic, touched. */
  const was = [S.project, S.bid, S.sel], root = document.createElement('div'), side = document.createElement('div'); root.style.cssText = 'position:fixed;left:0;top:0;width:390px;height:360px;display:flex;flex-direction:column;opacity:0'; document.body.append(root);
  try {
    S.project = await D.newProject('drone'); S.bid = S.project.boards[0].id; S.sel = new Set();
    for (const [view, key, X, Y] of [['schematic', 's-', 'sx', 'sy'], ['board', 'b-', 'x', 'y']]) {
      S.sel = new Set(); root.replaceChildren(); const m = await import(`./views/${view}.js`), api = (m.default || m[view] || Object.values(m).find(f => typeof f === 'function'))(root, side); await new Promise(r => setTimeout(r, 400));
      const c = S.project.boards[0].comps.find(q => q.ref === 'U1'), V = views[key + S.project.name + S.bid], el = [...root.querySelectorAll('canvas')][0]; el.setPointerCapture = () => {}; let bad = ''; const err = e => { bad = e.message; }; addEventListener('error', err);
      const at = () => { const r = el.getBoundingClientRect(); return [r.left + V.x + c[X] * V.k, r.top + V.y + c[Y] * V.k]; }, go = (t, id, x, y) => el.dispatchEvent(new PointerEvent(t, { pointerId: id, pointerType: 'touch', clientX: x, clientY: y, bubbles: true, buttons: t === 'pointerup' ? 0 : 1 }));
      const p0 = [c[X], c[Y]].join(), v0 = V.x; let [x, y] = at(); go('pointerdown', 1, x, y); go('pointermove', 1, x + 20, y); go('pointermove', 1, x + 40, y + 5); go('pointerup', 1, x + 40, y + 5);
      ok(`One finger looks around the ${view} and moves no part`, [c[X], c[Y]].join() === p0 && !S.sel.size && Math.abs(V.x - v0 - 40) < 1, `${V.x - v0}`);
      [x, y] = at(); go('pointerdown', 1, x, y); go('pointerup', 1, x, y); ok(`A tap in the ${view} selects`, S.sel.has('U1'), [...S.sel].join());
      const k0 = V.k; [x, y] = at(); go('pointerdown', 1, x, y); go('pointermove', 1, x + 9, y); go('pointerdown', 2, x + 60, y); go('pointermove', 2, x + 90, y); go('pointermove', 2, x + 130, y); go('pointerup', 2, x + 130, y); go('pointerup', 1, x + 9, y);
      ok(`Two fingers zoom the ${view}, and put back a part that had begun to move`, V.k > k0 * 1.2 && [c[X], c[Y]].join() === p0 && !bad, bad || `${(V.k / k0).toFixed(2)}x`); removeEventListener('error', err); api.destroy?.();
    }
  } finally { [S.project, S.bid, S.sel] = was; root.remove(); }
});
