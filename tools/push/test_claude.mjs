import { applyEntries, removeEntries, findMeal } from './claude_logic.mjs';
const meals = [{ id: 'm1', name: 'Frühstück', on: 'all', time: '07:00' }, { id: 'm2', name: 'Mittagessen', on: 'all' }, { id: 'm3', name: 'Abendessen', on: 'train' }, { id: 'm4', name: 'Pre-Workout', on: 'once', date: '2026-12-08' }];
const eat = { '2026-12-08': [{ id: 'x', name: 'alt', kcal: 1 }] };
const n = applyEntries(eat, meals, [{ id: 'a', ds: '2026-12-08', meal: 'Zmittag', name: 'Pasta', amt: 1, kcal: 650.4, protein: 24.26 }, { ds: '2026-12-08', meal: 'Frühstück', name: 'Ei', kcal: 80 }, { ds: '2026-12-08', meal: 'Snack', name: 'Apfel', kcal: 52 }, { ds: 'kaputt', name: 'x', kcal: 1 }, { id: 'a', ds: '2026-12-08', name: 'doppelt', kcal: 1 }]);
const L = eat['2026-12-08'], ok = [n === 3, L.length === 4, L[1].mealId === 'm2', L[1].kcal === 650, L[1].protein === 24.3, L[2].mealId === 'm1', L[3].mealId === null, findMeal(meals, 'Pre-Workout', '2026-12-08') === 'm4', findMeal(meals, 'Pre-Workout', '2026-12-09') === null, removeEntries(eat, ['a']) === 1, eat['2026-12-08'].length === 3];
console.log(ok.every(Boolean) ? 'OK' : 'FEHLER ' + JSON.stringify(ok));
