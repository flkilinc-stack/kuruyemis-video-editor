// Sinemagraf motorunun tarayıcı sürümü. engine/sinemagraf/*.py ile birebir aynı formüller;
// tests/parity.mjs iki sürümün aynı sonucu verdiğini doğrular.
// DATA = {axes:[{key,label,low,high}], flags:[{key,label,warning}], titles:[...], questions:[...], archetypes:[...]}
function createEngine(DATA) {
  const AX = DATA.axes.map(a => a.key);
  const AXB = Object.fromEntries(DATA.axes.map(a => [a.key, a]));
  const FLB = Object.fromEntries(DATA.flags.map(f => [f.key, f]));
  const PRIOR = 0.3;
  const clamp = (x, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, x));
  const titles = DATA.titles.map(t => ({ ...t, axes: Object.fromEntries(AX.map((k, i) => [k, t.v[i]])) }));
  const byId = Object.fromEntries(titles.map(t => [t.id, t]));

  function newProfile() {
    const axes = {};
    for (const k of AX) axes[k] = { w: PRIOR, wv: PRIOR * 0.5, wv2: PRIOR * 0.25, ex: 0 };
    return { axes, flags: {}, moods: {}, seen: new Set(), liked: [], disliked: [] };
  }
  const add = (s, target, weight) => { target = clamp(target); s.w += weight; s.wv += weight * target; s.wv2 += weight * target * target; };
  const pref = (p, k) => p.axes[k].wv / p.axes[k].w;
  function importance(p, k) {
    const s = p.axes[k], m = s.wv / s.w;
    const spread = Math.sqrt(Math.max(0, s.wv2 / s.w - m * m));
    const conf = clamp((s.w - PRIOR) / 3), ext = Math.abs(m - 0.5) * 2, cons = clamp(1 - spread * 2.5);
    return clamp(0.2 + 0.7 * conf * Math.max(ext, 0.3) * cons + s.ex);
  }
  const sens = (p, f) => p.flags[f] || 0;
  const raiseFlag = (p, f, lvl) => { p.flags[f] = clamp(Math.max(sens(p, f), lvl)); };

  function applyAnswer(p, qid, choices) {
    const q = DATA.questions.find(q => q.id === qid);
    for (const cid of [].concat(choices)) {
      const o = q.secenekler.find(o => o.id === cid);
      for (const [k, [t, w]] of Object.entries(o.axes || {})) add(p.axes[k], t, w);
      for (const [k, d] of Object.entries(o.importance || {})) p.axes[k].ex = clamp(p.axes[k].ex + d, 0, 0.5);
      for (const [f, l] of Object.entries(o.flags || {})) raiseFlag(p, f, l);
      for (const m of o.moods || []) p.moods[m] = (p.moods[m] || 0) + 1;
    }
  }
  function addLiked(p, t, w = 1) {
    for (const k of AX) add(p.axes[k], t.axes[k], w);
    for (const m of t.moods) p.moods[m] = (p.moods[m] || 0) + 0.5 * w;
    p.seen.add(t.id); if (!p.liked.includes(t.id)) p.liked.push(t.id);
  }
  function addDisliked(p, t, w = 0.6) {
    for (const k of AX) { const v = t.axes[k]; if (Math.abs(v - 0.5) >= 0.25) add(p.axes[k], 0.5 - Math.sign(v - 0.5) * 0.25, w); }
    for (const [f, i] of Object.entries(t.flags)) if (i >= 0.6) raiseFlag(p, f, Math.min(0.5, sens(p, f) + 0.2));
    p.seen.add(t.id); if (!p.disliked.includes(t.id)) p.disliked.push(t.id);
  }
  function feedback(p, t, fb) {
    const a = t.axes;
    if (fb === 'tam_benlik') addLiked(p, t, 1.5);
    else if (fb === 'begendim') addLiked(p, t, 1);
    else if (fb === 'idare_eder') addLiked(p, t, 0.2);
    else if (fb === 'sikiciydi') { add(p.axes.tempo, a.tempo + 0.3, 0.8); raiseFlag(p, 'yavas_acilis', Math.min(1, sens(p, 'yavas_acilis') + 0.25)); addDisliked(p, t, 0.3); }
    else if (fb === 'sonu_tatmin_etmedi') { add(p.axes.belirsizlik, a.belirsizlik - 0.3, 0.8); raiseFlag(p, 'kotu_final', Math.min(1, sens(p, 'kotu_final') + 0.3)); }
    else if (fb === 'fazla_karanlik') { add(p.axes.ton, a.ton - 0.3, 1.5); raiseFlag(p, 'sert_siddet', Math.min(1, sens(p, 'sert_siddet') + 0.15)); }
    else if (fb === 'kafa_karistirdi') add(p.axes.karmasiklik, a.karmasiklik - 0.3, 1.5);
    else if (fb === 'yarida_biraktim') addDisliked(p, t, 0.8);
    p.seen.add(t.id);
  }

  function describe(k, v) {
    const a = AXB[k];
    return v >= 0.65 ? a.high : v <= 0.35 ? a.low : `${a.label.toLocaleLowerCase('tr')} açısından dengeli`;
  }
  const cap = s => s.charAt(0).toLocaleUpperCase('tr') + s.slice(1);

  function score(p, t) {
    const sims = {}, imps = {};
    for (const k of AX) { sims[k] = 1 - Math.abs(pref(p, k) - t.axes[k]); imps[k] = importance(p, k); }
    const sumI = AX.reduce((s, k) => s + imps[k], 0);
    const weighted = AX.reduce((s, k) => s + imps[k] * sims[k], 0) / sumI;
    let pen = 0; for (const [f, i] of Object.entries(t.flags)) pen += sens(p, f) * i;
    pen = Math.min(0.25, 0.18 * pen);
    const totM = Object.values(p.moods).reduce((a, b) => a + b, 0) || 1;
    const bonus = 0.05 * t.moods.reduce((s, m) => s + (p.moods[m] || 0), 0) / totM;
    const raw = weighted - pen + bonus;
    const pct = Math.round(clamp(100 * (raw - 0.45) / 0.5, 1, 99));
    const verdict = pct >= 75 ? 'izle' : pct >= 55 ? 'dene' : 'izleme';
    const reasons = [], warnings = [];
    const cand = [...AX].sort((a, b) => imps[b] * sims[b] - imps[a] * sims[a]).filter(k => imps[k] >= 0.45 && sims[k] >= 0.8);
    const distinct = cand.filter(k => Math.abs(pref(p, k) - 0.5) >= 0.15);
    for (const k of (distinct.length ? distinct : cand.slice(0, 1)).slice(0, 3)) {
      const mine = describe(k, pref(p, k)), its = describe(k, t.axes[k]);
      reasons.push(`${cap(mine)} yapımları seviyorsun; ${mine === its ? 'bu yapım da tam öyle' : 'bu yapım ' + its}.`);
    }
    for (const k of [...AX].sort((a, b) => imps[b] * (1 - sims[b]) - imps[a] * (1 - sims[a]))) {
      if (imps[k] >= 0.45 && sims[k] <= 0.6 && warnings.length < 3)
        warnings.push(`Sen ${describe(k, pref(p, k))} yapımları seviyorsun ama bu yapım ${describe(k, t.axes[k])}.`);
    }
    for (const [f, i] of Object.entries(t.flags).sort((a, b) => b[1] * sens(p, b[0]) - a[1] * sens(p, a[0])))
      if (sens(p, f) >= 0.5 && i >= 0.5) warnings.push(`Dikkat: ${FLB[f].warning}.`);
    const slowGap = Math.max(0, pref(p, 'tempo') - t.axes.tempo) * importance(p, 'tempo');
    const slowFlag = (t.flags.yavas_acilis || 0) * sens(p, 'yavas_acilis');
    const dnf = Math.round(100 * clamp(0.08 + (1 - pct / 100) * 0.7 + 0.5 * slowGap + 0.25 * slowFlag));
    return { title: t, score: pct, verdict, reasons, warnings, dnf };
  }

  function recommend(p, n = 5, tip = null, div = 0.08) {
    const pool = titles.filter(t => !p.seen.has(t.id) && (!tip || t.tip === tip)).map(t => score(p, t));
    pool.sort((a, b) => b.score - a.score);
    const out = [], gc = {};
    while (pool.length && out.length < n) {
      let bi = 0, bv = -Infinity;
      pool.forEach((m, i) => { const v = m.score - 100 * div * m.title.turler.reduce((s, g) => s + (gc[g] || 0), 0); if (v > bv) { bv = v; bi = i; } });
      const best = pool.splice(bi, 1)[0]; out.push(best);
      for (const g of best.title.turler) gc[g] = (gc[g] || 0) + 1;
    }
    return out.sort((a, b) => b.score - a.score);
  }

  function archetypes(p) {
    return DATA.archetypes.map(a => {
      let acc = 0, tw = 0;
      for (const [k, t] of Object.entries(a.merkez)) { const w = importance(p, k); acc += w * (1 - Math.abs(pref(p, k) - t)); tw += w; }
      return { ...a, fit: acc / tw };
    }).sort((x, y) => y.fit - x.fit);
  }

  return { AX, AXB, FLB, titles, byId, newProfile, applyAnswer, addLiked, addDisliked, feedback, score, recommend, archetypes, pref, importance, sens, describe };
}
if (typeof module !== 'undefined') module.exports = { createEngine };
