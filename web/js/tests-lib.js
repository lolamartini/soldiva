// Shared helpers for the self-check. Reference values are analytic or independent, never this code's own output.
export const results = [], groups = [];
export const group = (name, fn) => groups.push([name, fn]);
export const near = (name, got, want, tol, unit = '') => results.push({ name, ok: Math.abs(got - want) <= Math.abs(want) * tol + (want === 0 ? tol : 0), got, want, tol, unit });
export const ok = (name, cond, note = '') => results.push({ name, ok: !!cond, got: note, want: '', tol: 0, unit: '' });
