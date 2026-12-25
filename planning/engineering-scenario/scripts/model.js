// Scenario engine. Shared by the command line and the calculator page, so both give the same answers.
function score(data, proposal) {
  const s = data.settings, cap = s.engineers * s.weeks, by = Object.fromEntries(data.items.map(i => [i.id, i]));
  const r = {name: proposal.name, conditional: proposal.conditional, cap, need: 0, used: 0, value: 0, full: 0, stuck: 0, built: [], cut: []};
  const groups = new Set(), covered = new Set(); // covered: work another item already replaces
  for (const id of proposal.items) {           // priority order: first listed is built first
    if (covered.has(id)) continue;
    let i = by[id];
    if (i.covers) { // don't count revenue twice if a replaced item is already built
      const dup = r.built.filter(b => i.covers.includes(b.id));
      i = {...i, value: Math.max(0, i.value - dup.reduce((t, b) => t + b.value, 0))};
    }
    if (i.group && groups.has(i.group)) continue; // two versions of the same thing: count once
    if (i.group) groups.add(i.group);
    const e = (i.effort + (i.plus ? by[i.plus].effort : 0)) * (1 + s.overrun / 100), eng = Math.min(i.maxEng, s.engineers);
    r.need += e; r.full += i.value;
    const late = e > eng * s.weeks + 1e-9, room = r.used + e <= cap + 1e-9;
    if (late || !room) { r.cut.push({...i, weeks: e, why: late ? `needs more than ${eng} engineers to finish in time` : 'no room'}); continue; }
    r.used += e; r.value += i.value; r.stuck += i.stuck; r.built.push({...i, weeks: e});
    (i.covers || []).forEach(c => covered.add(c));
  }
  r.spare = cap - r.used;
  r.adoption = (s.enrolled + r.stuck * s.eligible) / s.employees;
  r.rice = r.used ? r.value / s.avgCustomer * proposal.confidence / r.used : 0;
  return r;
}
// Largest overrun on every estimate, in whole %, before any revenue is lost. -1 if it doesn't fit at 0%.
function slack(data, proposal) {
  let last = -1;
  for (let o = 0; o <= 300; o++) {
    const r = score({...data, settings: {...data.settings, overrun: o}}, proposal);
    if (r.value < r.full) break;
    last = o;
  }
  return last;
}
function compare(data, proposals = data.proposals) {
  const rows = proposals.map(p => ({...score(data, p), slack: slack(data, p)}));
  // Most revenue wins; a tie goes to the one that can absorb the bigger overrun, then most spare weeks.
  const order = rows.filter(r => !r.conditional).sort((a, b) => b.value - a.value || b.slack - a.slack || b.spare - a.spare);
  return {rows, best: order[0]};
}
// --- command line only below ---
if (typeof require !== 'undefined' && typeof module !== 'undefined' && require.main === module) {
  const fs = require('fs'), path = require('path'), argv = process.argv.slice(2);
  const die = m => { console.error('ERROR ' + m); process.exit(1); };
  const file = argv.shift();
  if (!file || file.startsWith('--')) die('usage: node model.js <inputs.json> [--engineers N] [--weeks N] [--overrun PCT] [--set "item=weeks"]... [--html out.html]');
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  const num = (v, what) => { const n = Number(v); if (v === undefined || String(v).trim() === '' || !Number.isFinite(n) || n < 0) die(`${what} must be a number, 0 or more`); return n; };
  let html;
  while (argv.length) {
    const a = argv.shift(), v = argv.shift();
    if (['--engineers', '--weeks', '--overrun'].includes(a)) data.settings[a.slice(2)] = num(v, a);
    else if (a === '--set') {
      const at = (v || '').lastIndexOf('='), key = (v || '').slice(0, at).trim().toLowerCase();
      const it = data.items.find(i => [i.id, i.name, i.short].some(x => x.toLowerCase() === key));
      if (at < 0 || !it) die(`--set "${v}": use item=weeks, with one of: ${data.items.map(i => i.id).join(', ')}`);
      it.effort = num(v.slice(at + 1), it.name);
    } else if (a === '--html') html = v || die('--html needs a file name');
    else die('unknown option ' + a);
  }
  const ids = data.items.map(i => i.id);
  if (new Set(ids).size !== ids.length) die('two items share an id');
  for (const i of data.items) { num(i.effort, i.name + ' effort'); num(i.value, i.name + ' value'); if (!(i.maxEng > 0)) die(i.name + ' maxEng must be above 0'); }
  for (const p of data.proposals) for (const id of p.items) if (!ids.includes(id)) die(`${p.name} uses unknown item '${id}'`);
  for (const i of data.items) if (i.plus && !ids.includes(i.plus)) die(i.name + ' builds on unknown item ' + i.plus);
  const k = n => '£' + Math.round(n / 1000) + 'k', f = n => +n.toFixed(1), s = data.settings, {rows, best} = compare(data);
  console.log(`Capacity: ${s.engineers} engineers x ${s.weeks} weeks = ${f(s.engineers * s.weeks)} engineer-weeks. Estimates +${s.overrun}%.\n`);
  console.log('| Proposal | Revenue covered | Weeks used | Spare | Cut | Adoption | Can overrun by | RICE (linear) |\n|---|---|---|---|---|---|---|---|');
  for (const r of rows) console.log(`| ${r.name}${r === best ? ' (best)' : r.conditional ? ` (${r.conditional.toLowerCase()})` : ''} | ${k(r.value)} of ${k(s.atRisk)} | ${f(r.used)} | ${f(r.spare)} | ${r.cut.map(c => `${c.short} (${c.why})`).join(', ') || 'None'} | ${(r.adoption * 100).toFixed(1)}% | ${r.slack < 0 ? "Doesn't fit" : r.slack + '%'} | ${r.rice.toFixed(2)} |`);
  console.log(`\nBest: ${best.name}. "Can overrun by" is measured from the base estimates.`);
  if (html) {
    const tpl = fs.readFileSync(path.join(__dirname, '../assets/calculator.html'), 'utf8');
    const engine = fs.readFileSync(__filename, 'utf8').split('// --- command line')[0];
    const esc = data.title.replace(/[&<>]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;'}[c]));
    const out = tpl.replaceAll('__TITLE__', () => esc).replace('/*ENGINE*/', () => engine).replace('/*DATA*/', () => JSON.stringify(data).replace(/</g, '\\u003c'));
    fs.writeFileSync(html, out); console.log('Page written to ' + html);
  }
}
