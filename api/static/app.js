'use strict';
/* CRISP-N front end.
   Deliberately dependency-free: one HTML file, one stylesheet, this script.
   Nothing is fetched from a CDN, so the page works offline and inside an
   air-gapped deployment, and there is no build step to reproduce. */

const $ = (s) => document.querySelector(s);
const fmt = (v, d = 2) => (v === null || v === undefined || Number.isNaN(v))
  ? '—' : Number(v).toFixed(d);
const pct = (v, d = 1) => (v === null || v === undefined || Number.isNaN(v))
  ? '—' : (100 * Number(v)).toFixed(d) + '%';

let META = null;

/* ------------------------------------------------------------------ boot */
async function boot() {
  const prov = $('#provenance');
  try {
    const h = await (await fetch('/api/health')).json();
    if (h.status !== 'ok') {
      prov.innerHTML = `<span class="chip chip-bad">no trained model</span>`;
      $('#empty').innerHTML =
        `<p class="err">${h.detail || 'Model not loaded.'}</p>
         <p class="hint">Train one first:<br>
         <code>python scripts/train.py --out artifacts/crispn_model.joblib</code></p>`;
      $('#go').disabled = true;
      return;
    }
    META = await (await fetch('/api/metadata')).json();
    renderProvenance(META.provenance);
    fillRegions(META.provenance.regions || []);
    prefillMedians(META.ranges || {});
  } catch (e) {
    prov.innerHTML = `<span class="chip chip-bad">API unreachable</span>`;
    return;
  }
  loadValidation();
}

function renderProvenance(p) {
  const synthetic = p.data_source === 'synthetic';
  const chips = [
    `<span class="chip ${synthetic ? 'chip-warn' : 'chip-ok'}">${
      synthetic ? 'synthetic benchmark' : 'survey data'}</span>`,
    `<span class="chip">${Number(p.rows).toLocaleString()} fields</span>`,
    `<span class="chip">${p.learner}</span>`,
    `<span class="chip">${pct(1 - p.alpha, 0)} confidence</span>`,
    `<span class="chip">tolerance ${pct(p.tolerance, 0)}</span>`,
    `<span class="chip">${p.union_bound_tests} simultaneous tests</span>`,
  ];
  $('#provenance').innerHTML = chips.join('');
}

function fillRegions(regions) {
  const sel = $('#region');
  sel.innerHTML = regions.map((r) => `<option value="${r}">${r}</option>`).join('')
    || '<option value="">(none in model)</option>';
}

/* Pre-fill nitrogen with the training median so the first request is sensible
   rather than an arbitrary default the model has never seen. */
function prefillMedians(ranges) {
  const n = ranges['n_rate_kg_ha'];
  if (n && Number.isFinite(n.median)) $('#nrate').value = Math.round(n.median);
}

/* -------------------------------------------------------------- certify */
$('#form').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const btn = $('#go');
  const errp = $('#formerr');
  errp.hidden = true;
  btn.disabled = true;
  btn.textContent = 'Certifying…';

  const fd = new FormData(ev.target);
  const body = {};
  for (const [k, v] of fd.entries()) {
    if (v === '' || v === null) continue;
    body[k] = (k === 'region' || k === 'variety_type') ? v : Number(v);
  }

  try {
    const r = await fetch('/api/certify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!r.ok) {
      const d = await r.json().catch(() => ({}));
      throw new Error(typeof d.detail === 'string'
        ? d.detail : JSON.stringify(d.detail || r.statusText));
    }
    render(await r.json());
  } catch (e) {
    errp.textContent = e.message;
    errp.hidden = false;
  } finally {
    btn.disabled = false;
    btn.textContent = 'Request certificate';
  }
});

function render(c) {
  $('#empty').hidden = true;
  $('#out').hidden = false;

  $('#cmsr').textContent = Math.round(100 * c.cmsr);
  $('#nout').textContent = fmt(c.nitrogen_withdrawn_kg_ha, 1);
  $('#nkeep').textContent = fmt(c.nitrogen_retained_kg_ha, 1);
  $('#yhat').textContent = fmt(c.predicted_yield_t_ha, 2);
  $('#conf').textContent = pct(c.confidence, 0);

  const line = $('#verdictline');
  const tier = $('#tierline');
  if (c.abstained) {
    line.textContent = 'No certificate issued — the method abstains.';
    tier.textContent = 'The bound could not be computed for this field class, '
      + 'so no claim is made in either direction. This is not advice to keep '
      + 'the current rate; it means this data cannot answer the question.';
  } else if (c.cmsr <= 0) {
    line.textContent = 'No reduction can be certified.';
    tier.textContent = 'Even the smallest tested cut has an upper bound on yield '
      + `loss above the ${pct(c.tolerance, 0)} tolerance for this field class.`;
  } else {
    line.textContent = `Up to ${Math.round(100 * c.cmsr)}% of granular urea `
      + 'can be withdrawn within tolerance.';
    tier.textContent = c.evidence_tier === 'evidence-backed'
      ? 'Evidence-backed: this depth retains at least 75% of conventional '
        + 'nitrogen, the range where trial meta-analysis found no detectable '
        + 'yield penalty.'
      : 'Experimental: the statistics support this depth, but it goes beyond '
        + 'the 75% retention band where field trials provide a base. Treat it '
        + 'as a research setting, not extension advice.';
  }

  /* dose ladder */
  const tol = c.tolerance;
  $('#ladder').innerHTML = c.ladder.map((r) => {
    const rel = r.relative_upper;
    const frac = rel === null ? 1 : Math.min(rel / (tol * 2), 1);
    const cls = r.certified ? 'yes' : 'no';
    const val = rel === null
      ? 'bound unavailable'
      : `bound ${fmt(r.certified_upper_t_ha, 3)} t/ha = ${pct(rel, 1)} of yield`;
    return `<div class="rung ${cls}">
      <div class="d">${Math.round(100 * r.dose)}%</div>
      <div>
        <div class="bar"><i style="width:${(100 * frac).toFixed(1)}%"></i></div>
        <div class="v">${val}</div>
      </div>
      <div class="tick">${r.certified ? '✓' : '·'}</div>
    </div>`;
  }).join('');

  /* nano scenario */
  const n = c.nano;
  $('#nano').innerHTML = `
    <div><b>Evidence tier</b><span>${String(n.evidence_tier).replace(/_/g, ' ')}</span></div>
    <div><b>Granular N retained</b><span>${fmt(n.granular_n_retained_kg_ha, 1)} kg/ha</span></div>
    <div><b>Worst case yield change</b><span>${pct(n.worst_case_rel_change, 1)}</span></div>
    <div><b>Best case yield change</b><span>${pct(n.best_case_rel_change, 1)}</span></div>
    <div><b>Nano sprays suggested</b><span>${n.nano_sprays_suggested}</span></div>`;

  const wb = $('#warnbox');
  if (c.warnings && c.warnings.length) {
    $('#warnings').innerHTML = c.warnings.map((w) => `<li>${w}</li>`).join('');
    wb.hidden = false;
  } else { wb.hidden = true; }
}

/* ----------------------------------------------------------- validation */
async function loadValidation() {
  const box = $('#validation');
  try {
    const r = await (await fetch('/api/results')).json();
    const rep = r['report.json'];
    if (!rep) {
      box.innerHTML = '<span class="chip chip-warn">no pipeline run found — '
        + 'run scripts/run_pipeline.py</span>';
      return;
    }
    const cards = [];
    const fc = rep.false_certification;
    const ac = rep.cmsr_accuracy;
    const nit = rep.nitrogen;

    if (nit) {
      cards.push(stat('Fields given a cut', pct(nit.share_any_cut, 1),
        `mean certified cut ${pct(nit.mean_certified_cut, 1)}`));
      cards.push(stat('Nitrogen released', fmt(nit.mean_n_saved_kg_ha, 1) + ' kg/ha',
        `from a mean of ${fmt(nit.mean_applied_kg_ha, 0)} kg/ha applied`));
    }
    if (fc && fc.n_certified > 0) {
      cards.push(stat('False certification (class)', pct(fc.class_fcr, 1),
        `target at most ${pct(rep.options ? 0.10 : 0.10, 0)}`));
      cards.push(stat('Field-level exceedance', pct(fc.field_fcr, 1),
        'individual fields above tolerance inside certified classes'));
    }
    if (ac) {
      cards.push(stat('Matches oracle frontier', pct(ac.exact_match, 1),
        `over-issued ${pct(ac.over_issued, 1)} · under-issued ${pct(ac.under_issued, 1)}`));
    }
    const gc = rep.group_coverage;
    if (gc && gc.length) {
      const mean = gc.reduce((a, b) => a + (b.group_coverage || 0), 0) / gc.length;
      cards.push(stat('Group coverage', pct(mean, 1),
        `target ${pct(rep.target_coverage ?? 0.9, 0)} across ${gc.length} doses`));
    }
    const ic = rep.individual_coverage;
    if (ic && ic.length) {
      const wr = ic.reduce((a, b) => a + (b.width_ratio || 0), 0) / ic.length;
      cards.push(stat('Individual bound width', fmt(wr, 1) + '×',
        'wider than the class bound — why certification is per class'));
    }
    cards.push(stat('Runtime', fmt(rep.runtime_seconds, 0) + ' s',
      `${rep.data ? Number(rep.data.rows).toLocaleString() : '—'} fields, ${rep.union_bound_tests} tests`));

    box.innerHTML = cards.join('');
  } catch (e) {
    box.innerHTML = `<span class="chip chip-bad">could not load results</span>`;
  }
}

const stat = (label, value, note) =>
  `<div class="stat"><b>${label}</b><span>${value}</span><em>${note || ''}</em></div>`;

boot();
