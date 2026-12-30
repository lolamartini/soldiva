import { group, near, ok } from './tests-lib.js';
group('spice', async () => {
  const { parseDeck, transient, dcOp, acSweep, sampleAt } = await import('./sim/spice.js');
  let c = parseDeck('V1 in 0 PULSE(0 5 0 1n 1n 1 2)\nR1 in out 1k\nC1 out 0 1u\n.tran 10u 5m'), r = transient(c);
  near('RC charge at 1 time constant', sampleAt(r.t, r.v.out, 1e-3), 5 * (1 - Math.exp(-1)), 0.003, 'V');
  near('RC charge at 3 time constants', sampleAt(r.t, r.v.out, 3e-3), 5 * (1 - Math.exp(-3)), 0.003, 'V');
  c = parseDeck('V1 in 0 PULSE(0 10 0 1n 1n 1 2)\nR1 in a 1\nL1 a out 10u\nC1 out 0 1u\n.tran 50n 60u'); r = transient(c);
  { const L = 1e-5, C = 1e-6, a = 1 / (2 * L), w0 = 1 / Math.sqrt(L * C), wd = Math.sqrt(w0 * w0 - a * a); near('RLC first overshoot peak', Math.max(...r.v.out), 10 * (1 + Math.exp(-a * Math.PI / wd)), 0.005, 'V'); const t = 40e-6; near('RLC ringing at 40 µs', sampleAt(r.t, r.v.out, t), 10 * (1 - Math.exp(-a * t) * (Math.cos(wd * t) + a / wd * Math.sin(wd * t))), 0.005, 'V'); }
  let o = dcOp(parseDeck('V1 a 0 5\nR1 a d 1k\nD1 d 0 DX\n.model DX D(is=1e-14)'));
  { let v = 0.7; for (let i = 0; i < 100; i++) v = 0.025852 * Math.log((5 - v) / 1000 / 1e-14 + 1); near('Diode operating point', o.d, v, 1e-4, 'V'); }
  o = dcOp(parseDeck('V1 d 0 10\nV2 g 0 4\nRD d x 100\nM1 x g 0 N\n.model N NMOS(vto=2 kp=0.02 lambda=0.000001)')); near('MOSFET in saturation', o.x, 10 - 100 * 0.5 * 0.02 * 4, 0.01, 'V');
  o = dcOp(parseDeck('V1 c 0 10\nVB bb 0 5\nRB bb b 430k\nRC c x 1k\nQ1 x b 0 T\n.model T NPN(bf=100 is=1e-14)')); near('BJT collector voltage', o.x, 9, 0.01, 'V');
  const a = acSweep(parseDeck('V1 in 0 AC 1\nL1 in a 100u\nR1 a out 2\nC1 out 0 1u\n.ac dec 200 1k 1meg'));
  { let m = 0, k = 0; a.v.out.re.forEach((x, i) => { const g = Math.hypot(x, a.v.out.im[i]); if (g > m) { m = g; k = i; } }); const Q = Math.sqrt(1e-4 / 1e-6) / 2; near('LC filter resonance', a.f[k], 1 / (2 * Math.PI * Math.sqrt(1e-10)) * Math.sqrt(1 - 1 / (2 * Q * Q)), 0.01, 'Hz'); near('LC filter peak gain', m, Q / Math.sqrt(1 - 1 / (4 * Q * Q)), 0.01); }
  const buck = 'V1 in 0 12\nS1 in sw g 0 SW\nVG g 0 PULSE(0 1 0 5n 5n 0.823u 2u)\nD1 0 sw DS\nL1 sw out 10u\nR1 lx 0 1\nC1 out 0 47u\nRL out 0 2.5\n.model SW SW(ron=0.01 roff=1meg vt=0.5 vh=0.2)\n.model DS D(is=1e-6 n=1.05 rs=0.02)\n.tran 50n 1.2m 1.0m';
  const t0 = performance.now(); r = transient(parseDeck(buck)); const ms = performance.now() - t0;
  { let s = 0; for (let i = 1; i < r.t.length; i++) s += (r.v.out[i] + r.v.out[i - 1]) / 2 * (r.t[i] - r.t[i - 1]); const avg = s / (r.t[r.t.length - 1] - r.t[0]); const D = 0.828 / 2, vd = 1.05 * 0.025852 * Math.log(2 / 1e-6) + 0.02 * 2; near('Buck converter average output', avg, 12 * D - vd * (1 - D), 0.02, 'V'); let i0 = Infinity, i1 = -Infinity; r.v['i(l1)'].forEach((i, k) => { if (r.t[k] > 1.195e-3) { i0 = Math.min(i0, i); i1 = Math.max(i1, i); } }); near('Buck inductor ripple', i1 - i0, (12 - avg) * D * 2e-6 / 1e-5, 0.03, 'A'); ok('Buck run time', ms < 4000, `${ms.toFixed(0)} ms, ${r.steps} steps, ${r.rejects} rejected`); }
  r = transient(parseDeck('V1 a 0 SIN(0 10 1k)\nL1 a 0 1m\nL2 b 0 4m\nK1 L1 L2 0.999\nRL b 0 10k\n.tran 1u 3m')); near('Coupled inductors step up 2:1', Math.max(...r.v.b.slice(r.v.b.length / 3)), 20, 0.01, 'V');
});

