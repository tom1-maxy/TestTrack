// Reine Logik (ohne Firebase/Web-Push), damit sie lokal testbar ist.
export const EARLY = 3 * 60e3;   // bis 3 Min. zu früh senden (Action läuft nur alle ~5 Min.)
export const LATE = 90 * 60e3;   // was mehr als 90 Min. zu spät wäre, verfällt
// docs: [{id, data}] eines Nutzers aus users/{uid}/push
export function dueFor(docs, now) {
  const by = Object.fromEntries(docs.map(d => [d.id, d.data || {}]));
  const sent = { ...((by.state || {}).sent || {}) };
  const items = [...((by.plan || {}).items || []), ...((by.test || {}).items || [])];
  const due = items.filter(i => i && i.id && typeof i.at === 'number' && i.at <= now + EARLY && i.at > now - LATE && !sent[i.id])
    .sort((a, b) => a.at - b.at);
  const subs = docs.filter(d => d.id.startsWith('sub_') && d.data && d.data.sub && d.data.sub.endpoint).map(d => ({ id: d.id, sub: d.data.sub }));
  // alte «gesendet»-Einträge (älter als 3 Tage) aufräumen
  for (const k of Object.keys(sent)) if (sent[k] < now - 3 * 864e5) delete sent[k];
  return { due, subs, sent };
}
