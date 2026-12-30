import { results, groups } from './tests-lib.js';
const only = new URLSearchParams(location.search).get('only');
const run = async () => {
  for (const [name, fn] of groups) { if (only && !only.split(',').includes(name)) continue; const n = results.length; try { await fn(); } catch (e) { results.push({ name: name + ' crashed', ok: false, got: e.stack, want: '', tol: 0, unit: '' }); } results.slice(n).forEach(r => (r.group = name)); }
  const f = x => typeof x === 'number' ? Number(x.toPrecision(5)) : x;
  document.getElementById('s').textContent = `${results.filter(r => r.ok).length} of ${results.length} checks pass.`;
  document.getElementById('t').innerHTML = results.map(r => `<tr><td class="${r.ok ? 'p' : 'f'}">${r.ok ? 'pass' : 'FAIL'}</td><td>${r.group}</td><td>${r.name}${r.src ? `<br><small>${r.src}</small>` : ''}</td><td>${f(r.got)} ${r.unit}</td><td>${r.want === '' ? '' : 'expected ' + f(r.want)}</td></tr>`).join('');
  window.__done = results;
};
for (const m of ['./tests-sim.js', './tests-eda.js', './tests-sys.js', './tests-more.js', './tests-robust.js', './tests-flex.js', './tests-agent.js', './tests-glasses.js', './tests-wisp.js', './tests-lit.js', './tests-phone.js']) { try { await import(m); } catch (e) { if (!/Failed to fetch/.test(e.message)) results.push({ name: m, ok: false, got: e.stack, want: '', unit: '' }); } }
run();
