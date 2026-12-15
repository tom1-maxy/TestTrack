// Reine Logik für «Claude trägt ein» (ohne Firebase, lokal testbar: node tools/push/test_claude.mjs)
export const FKEYS = ['kcal', 'protein', 'fat', 'satfat', 'carbs', 'sugar', 'fiber', 'salt'];
const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z]/g, '');
const ALIAS = { fruhstuck: ['fruhstuck', 'zmorge', 'morgenessen', 'breakfast'], mittagessen: ['mittagessen', 'zmittag', 'mittag', 'lunch'], abendessen: ['abendessen', 'znacht', 'abend', 'dinner'] };
export function findMeal(meals, name, ds) {
  if (!name) return null; const n = norm(name);
  const ok = m => m.on === 'once' ? m.date === ds : !(m.from && ds < m.from) && !(m.to && ds > m.to);
  const list = meals.filter(ok);
  let m = list.find(x => norm(x.name) === n);
  if (!m) for (const [k, al] of Object.entries(ALIAS)) if (al.includes(n)) m = list.find(x => norm(x.name) === k || al.includes(norm(x.name)));
  if (!m) m = list.find(x => norm(x.name).includes(n) || n.includes(norm(x.name)));
  return m ? m.id : null;
}
export function applyEntries(eat, meals, entries) {
  let n = 0;
  for (const e of entries) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(e.ds || '') || !e.name || !(+e.kcal >= 0)) continue;
    const d = { id: e.id || 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7), mealId: findMeal(meals, e.meal, e.ds), name: String(e.name).slice(0, 120), amt: +e.amt || 1, unit: e.unit || 'Portion', src: 'claude' };
    if (e.kind === 'shake') { d.kind = 'shake'; d.mealId = null; d.shakeId = null; d.planId = null; d.items = Array.isArray(e.items) ? e.items.slice(0, 30) : [];
      if (!d.items.length) { const per = {}; for (const k of FKEYS) per[k] = e[k] === undefined || e[k] === '' ? '' : +e[k] / ((+e.amt || 1)); d.items = [{ name: String(e.name).slice(0, 120), unit: 'Portion', per, por: [{ l: 'Portion', g: 100 }], amt: +e.amt || 1, pu: 'Portion' }]; } }
    for (const k of FKEYS) d[k] = e[k] === undefined || e[k] === '' || e[k] === null ? '' : Math.round(+e[k] * (k === 'kcal' ? 1 : 10)) / (k === 'kcal' ? 1 : 10);
    (eat[e.ds] = eat[e.ds] || []);
    if (eat[e.ds].some(x => x.id === d.id)) continue;
    eat[e.ds].push(d); n++;
  }
  return n;
}
export function removeEntries(eat, ids) {
  let n = 0; const s = new Set(ids);
  for (const ds of Object.keys(eat)) { const b = eat[ds].length; eat[ds] = eat[ds].filter(x => !s.has(x.id)); n += b - eat[ds].length; }
  return n;
}
