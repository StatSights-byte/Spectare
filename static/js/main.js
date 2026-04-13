/**
 * Spectāre – main.js
 * Fetches live data from the Flask API and drives the UI.
 */

'use strict';

// ── STATE ────────────────────────────────────────────────────────────────────

let darkMode = window.matchMedia('(prefers-color-scheme: dark)').matches;
let currentYear  = new Date().getFullYear();
let currentMonth = new Date().getMonth() + 1;

const CAT_COLORS = {
  Housing:       '#8B3A2A',
  Food:          '#B8860B',
  Transport:     '#2D5A3D',
  Health:        '#1A3A5C',
  Entertainment: '#6B3E1E',
  Other:         '#9B8575',
  Salary:        '#2D5A3D',
};

const FONT     = "'DM Sans', sans-serif";
const MONO     = "'DM Mono', monospace";

let donutChart, lineChart, projChart;

// ── DARK / LIGHT MODE ────────────────────────────────────────────────────────

function applyMode() {
  const r   = document.documentElement;
  const btn = document.getElementById('modeBtn');

  if (darkMode) {
    r.style.setProperty('--parchment',      '#1A1208');
    r.style.setProperty('--parchment-dark', '#251A0C');
    r.style.setProperty('--ink',            '#F0E6D3');
    r.style.setProperty('--ink-mid',        '#C9A87A');
    r.style.setProperty('--choco',          '#D4A843');
    r.style.setProperty('--ink-light',      '#8B7355');
    r.style.setProperty('--stone',          '#2E2010');
    r.style.setProperty('--stone-dark',     '#3D2C18');
    r.style.setProperty('--terra-pale',     '#2A1208');
    r.style.setProperty('--verde-pale',     '#0D1F14');
    r.style.setProperty('--gold-pale',      '#1F1500');
    r.style.setProperty('--gold',           '#D4A843');
    if (btn) btn.textContent = '☀ Light';
  } else {
    r.style.setProperty('--parchment',      '#F7F0E6');
    r.style.setProperty('--parchment-dark', '#EDE0CC');
    r.style.setProperty('--ink',            '#2C1A0E');
    r.style.setProperty('--ink-mid',        '#5C3D2A');
    r.style.setProperty('--choco',          '#3B1F0E');
    r.style.setProperty('--ink-light',      '#8B6B52');
    r.style.setProperty('--stone',          '#E8DDD0');
    r.style.setProperty('--stone-dark',     '#C9BAA8');
    r.style.setProperty('--terra-pale',     '#F2E8E3');
    r.style.setProperty('--verde-pale',     '#E4F0E8');
    r.style.setProperty('--gold-pale',      '#FAF0D7');
    r.style.setProperty('--gold',           '#C8920A');
    if (btn) btn.textContent = '◑ Dark';
  }
  rebuildCharts();
}

function toggleMode() { darkMode = !darkMode; applyMode(); }

function chartColors() {
  return darkMode
    ? { grid: 'rgba(240,230,211,0.07)', tick: '#C9A87A' }
    : { grid: 'rgba(139,58,42,0.07)',   tick: '#5C3D2A' };
}

function getBg() { return darkMode ? '#1A1208' : '#F7F0E6'; }

// ── NAV TABS ─────────────────────────────────────────────────────────────────

function showTab(id, btn) {
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');

  if (id === 'transactions') loadTransactions();
  if (id === 'goals')        loadGoals();
  if (id === 'stocks')       loadStocks();
  if (id === 'caps')         loadCaps();
}

// ── PERIOD SELECTOR ──────────────────────────────────────────────────────────

function onPeriodChange(val) {
  const [y, m] = val.split('-').map(Number);
  currentYear  = y;
  currentMonth = m;
  loadOverview();
}

// ── FORMAT HELPERS ───────────────────────────────────────────────────────────

function fmt(n)  { return '$' + Number(n).toLocaleString('en-US', { minimumFractionDigits: 0 }); }
function fmtK(v) {
  if (v >= 1_000_000) return '$' + (Math.round(v / 100_000) / 10) + 'M';
  if (v >= 1_000)     return '$' + Math.round(v / 1_000) + 'K';
  return '$' + Math.round(v);
}
function fv(monthly, rate, years) {
  const r = rate / 12, n = years * 12;
  if (r === 0) return monthly * n;
  return monthly * ((Math.pow(1 + r, n) - 1) / r);
}

// ── OVERVIEW ─────────────────────────────────────────────────────────────────

async function loadOverview() {
  try {
    const [summary, trend, goalsSummary] = await Promise.all([
      fetch(`/api/summary?year=${currentYear}&month=${currentMonth}`).then(r => r.json()),
      fetch('/api/summary/trend?months=6').then(r => r.json()),
      fetch('/api/goals/summary').then(r => r.json()),
    ]);

    // Metric cards
    document.getElementById('metricIncome').textContent   = fmt(summary.total_income);
    document.getElementById('metricExpenses').textContent = fmt(summary.total_expenses);
    document.getElementById('metricSavings').textContent  = fmt(summary.net_savings);
    document.getElementById('metricGoals').textContent    =
      `${goalsSummary.on_track} / ${goalsSummary.total}`;
    document.getElementById('metricSavingsRate').textContent =
      summary.savings_rate + '% savings rate';

    // Bar chart rows
    renderBars(summary.by_category);

    // Rebuild charts with fresh data
    buildDonut(summary.by_category);
    buildLine(trend);
  } catch (e) {
    console.error('Overview load error:', e);
  }
}

function renderBars(byCategory) {
  const container = document.getElementById('barRows');
  if (!container) return;
  const entries = Object.entries(byCategory).sort((a, b) => b[1] - a[1]);
  const max     = Math.max(...entries.map(e => e[1]), 1);

  container.innerHTML = entries.map(([cat, amt]) => `
    <div class="bar-row">
      <div class="bar-label">${cat}</div>
      <div class="bar-track">
        <div class="bar-fill" style="width:${Math.round(amt / max * 100)}%;background:${CAT_COLORS[cat] || '#9B8575'}"></div>
      </div>
      <div class="bar-amt">${fmt(amt)}</div>
    </div>`).join('');
}

// ── CHARTS ───────────────────────────────────────────────────────────────────

function buildDonut(byCategory) {
  if (donutChart) donutChart.destroy();
  const labels = Object.keys(byCategory);
  const data   = Object.values(byCategory);
  const colors = labels.map(l => CAT_COLORS[l] || '#9B8575');
  const c      = chartColors();

  donutChart = new Chart(document.getElementById('donut'), {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{ data, backgroundColor: colors, borderWidth: 2, borderColor: getBg() }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '62%',
      plugins: {
        legend: {
          position: 'right',
          labels: { boxWidth: 10, font: { size: 10, family: FONT }, color: c.tick },
        },
      },
    },
  });
}

function buildLine(trend) {
  if (lineChart) lineChart.destroy();
  const c = chartColors();

  lineChart = new Chart(document.getElementById('lineChart'), {
    type: 'line',
    data: {
      labels: trend.map(t => t.label),
      datasets: [
        {
          label: 'Income',
          data: trend.map(t => t.income),
          borderColor: '#2D5A3D', backgroundColor: 'rgba(45,90,61,0.08)',
          tension: 0.4, fill: true, borderWidth: 2,
          pointRadius: 4, pointBackgroundColor: '#2D5A3D',
        },
        {
          label: 'Expenses',
          data: trend.map(t => t.expenses),
          borderColor: '#8B3A2A', backgroundColor: 'rgba(139,58,42,0.08)',
          tension: 0.4, fill: true, borderWidth: 2,
          pointRadius: 4, pointBackgroundColor: '#8B3A2A', borderDash: [5, 3],
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: {
          ticks: { callback: v => '$' + v.toLocaleString(), font: { family: FONT, size: 10 }, color: c.tick },
          grid: { color: c.grid },
        },
        x: { grid: { display: false }, ticks: { font: { family: FONT, size: 10 }, color: c.tick, autoSkip: false } },
      },
    },
  });
}

function buildProj(monthly = 500, years = 20) {
  if (projChart) projChart.destroy();
  const c      = chartColors();
  const labels = ['Now', ...Array.from({ length: years }, (_, i) => `Yr ${i + 1}`)];

  projChart = new Chart(document.getElementById('projChart'), {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: 'Conservative',
          data: labels.map((_, i) => Math.round(fv(monthly, 0.04, i))),
          borderColor: '#2D5A3D', backgroundColor: 'rgba(45,90,61,0.07)',
          tension: 0.4, fill: true, borderWidth: 2, pointRadius: 0,
        },
        {
          label: 'Moderate',
          data: labels.map((_, i) => Math.round(fv(monthly, 0.07, i))),
          borderColor: '#1A3A5C', backgroundColor: 'rgba(26,58,92,0.07)',
          tension: 0.4, fill: true, borderWidth: 2, pointRadius: 0, borderDash: [5, 3],
        },
        {
          label: 'Aggressive',
          data: labels.map((_, i) => Math.round(fv(monthly, 0.10, i))),
          borderColor: '#B8860B', backgroundColor: 'rgba(184,134,11,0.07)',
          tension: 0.4, fill: true, borderWidth: 2, pointRadius: 0, borderDash: [2, 2],
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: {
          ticks: { callback: v => fmtK(v), font: { family: FONT, size: 10 }, color: c.tick },
          grid: { color: c.grid },
        },
        x: { grid: { display: false }, ticks: { maxTicksLimit: 8, font: { family: FONT, size: 10 }, color: c.tick } },
      },
    },
  });
}

function updateProjChart() {
  const monthly = parseFloat(document.getElementById('sMonthly').value);
  const years   = parseFloat(document.getElementById('sYears').value);
  document.getElementById('sMonthlyOut').textContent = '$' + monthly;
  document.getElementById('sYearsOut').textContent   = years;
  document.getElementById('sConserv').textContent    = fmtK(fv(monthly, 0.04, years));
  document.getElementById('sModerate').textContent   = fmtK(fv(monthly, 0.07, years));
  document.getElementById('sAggress').textContent    = fmtK(fv(monthly, 0.10, years));
  if (projChart) buildProj(monthly, years);
}

function rebuildCharts() {
  // Re-fetch current data and rebuild every visible chart
  loadOverview();
  if (document.getElementById('projChart')) {
    const m = parseFloat(document.getElementById('sMonthly')?.value || 500);
    const y = parseFloat(document.getElementById('sYears')?.value   || 20);
    buildProj(m, y);
  }
}

// ── TRANSACTIONS ─────────────────────────────────────────────────────────────

async function loadTransactions() {
  try {
    const txns = await fetch(`/api/transactions?year=${currentYear}&month=${currentMonth}`)
                   .then(r => r.json());
    renderTransactions(txns);
  } catch (e) { console.error(e); }
}

function renderTransactions(txns) {
  const el = document.getElementById('txList');
  if (!el) return;
  if (!txns.length) { el.innerHTML = '<p style="color:var(--ink-light);font-style:italic;padding:8px 0">No transactions this month.</p>'; return; }
  el.innerHTML = txns.slice().reverse().map(t => `
    <div class="tx-row">
      <div>
        <div class="tx-name">${t.name}</div>
        <div class="tx-cat">${t.category} · ${t.date}</div>
      </div>
      <div style="display:flex;align-items:center;gap:10px">
        <div class="tx-amt ${t.type === 'income' ? 'inc' : 'exp'}">
          ${t.type === 'income' ? '+' : '-'}${fmt(t.amount)}
        </div>
        <button onclick="deleteTx(${t.id})" style="background:none;border:none;cursor:pointer;color:var(--ink-light);font-size:14px" title="Delete">✕</button>
      </div>
    </div>`).join('');
}

async function addTx() {
  const name     = document.getElementById('txName').value.trim();
  const amount   = parseFloat(document.getElementById('txAmt').value);
  const type     = document.getElementById('txType').value;
  const category = document.getElementById('txCat').value;
  if (!name || isNaN(amount)) return;

  try {
    await fetch('/api/transactions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, amount, type, category }),
    });
    document.getElementById('txName').value = '';
    document.getElementById('txAmt').value  = '';
    loadTransactions();
    loadOverview();
  } catch (e) { console.error(e); }
}

async function deleteTx(id) {
  await fetch(`/api/transactions/${id}`, { method: 'DELETE' });
  loadTransactions();
  loadOverview();
}

// ── GOALS ─────────────────────────────────────────────────────────────────────

async function loadGoals() {
  try {
    const goalsList = await fetch('/api/goals').then(r => r.json());
    renderGoals(goalsList);
  } catch (e) { console.error(e); }
}

function renderGoals(goalsList) {
  const el = document.getElementById('goalList');
  if (!el) return;
  if (!goalsList.length) { el.innerHTML = '<p style="color:var(--ink-light);font-style:italic;padding:8px 0">No goals yet. Add one above.</p>'; return; }
  el.innerHTML = goalsList.map(g => `
    <div class="goal-row">
      <div class="goal-header">
        <span class="goal-name">${g.name}</span>
        <span style="display:flex;align-items:center;gap:10px">
          <span class="goal-pct">${g.percent}% · ${fmt(g.saved)} / ${fmt(g.target)}</span>
          <button onclick="deleteGoal(${g.id})" style="background:none;border:none;cursor:pointer;color:var(--ink-light);font-size:13px" title="Delete">✕</button>
        </span>
      </div>
      <div class="goal-track">
        <div class="goal-fill" style="width:${g.percent}%"></div>
      </div>
    </div>`).join('');
}

async function addGoal() {
  const name   = document.getElementById('goalName').value.trim();
  const target = parseFloat(document.getElementById('goalTarget').value);
  const saved  = parseFloat(document.getElementById('goalSaved').value) || 0;
  if (!name || isNaN(target)) return;

  try {
    await fetch('/api/goals', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, target, saved }),
    });
    ['goalName', 'goalTarget', 'goalSaved'].forEach(id => document.getElementById(id).value = '');
    loadGoals();
  } catch (e) { console.error(e); }
}

async function deleteGoal(id) {
  await fetch(`/api/goals/${id}`, { method: 'DELETE' });
  loadGoals();
}

// ── STOCKS ───────────────────────────────────────────────────────────────────

async function loadStocks() {
  const el = document.getElementById('stockList');
  if (el) el.innerHTML = '<div style="color:var(--ink-light);font-style:italic;padding:8px 0">Loading market data…</div>';

  try {
    const data = await fetch('/api/stocks').then(r => r.json());
    renderStocks(data);
  } catch (e) {
    if (el) el.innerHTML = '<div style="color:var(--terra)">Could not load market data.</div>';
    console.error(e);
  }
}

function renderStocks(data) {
  const el = document.getElementById('stockList');
  if (!el) return;
  el.innerHTML = data.map(s => {
    const up  = s.change_pct >= 0;
    const pct = (up ? '+' : '') + s.change_pct.toFixed(2) + '%';
    return `
      <div class="stock-row">
        <div>
          <div class="stock-ticker">${s.ticker}</div>
          <div class="stock-name-sub">${s.name}</div>
        </div>
        <div style="text-align:right">
          <div class="stock-price-val">$${s.price.toFixed(2)}</div>
          <span class="badge ${up ? 'up' : 'down'}">${pct}</span>
        </div>
      </div>`;
  }).join('');
}

// ── SPENDING CAPS ─────────────────────────────────────────────────────────────

async function loadCaps() {
  try {
    const status = await fetch(`/api/caps/status?year=${currentYear}&month=${currentMonth}`)
                     .then(r => r.json());
    renderCaps(status);
  } catch (e) { console.error(e); }
}

function renderCaps(status) {
  const el = document.getElementById('capsList');
  if (!el) return;

  if (!status.length) {
    el.innerHTML = '<p style="color:var(--ink-light);font-style:italic;padding:8px 0">No caps set yet. Add one above to start tracking.</p>';
    return;
  }

  el.innerHTML = status.map(c => {
    if (c.status === 'uncapped') {
      return `
        <div class="cap-row">
          <div class="cap-info">
            <div class="cap-name">${c.category}</div>
            <div class="cap-detail" style="color:var(--ink-light);font-style:italic">No cap set · spent $${c.spent.toFixed(2)}</div>
          </div>
          <div style="display:flex;align-items:center;gap:8px">
            <span class="cap-badge uncapped">No limit</span>
          </div>
        </div>`;
    }

    const pct       = Math.min(c.percent, 100);
    const barColor  = c.over ? 'var(--terra)' : (c.percent >= 80 ? 'var(--gold)' : 'var(--verde-light)');
    const badgeCls  = c.over ? 'over' : (c.percent >= 80 ? 'warn' : 'ok');
    const badgeTxt  = c.over ? `Over by $${(c.spent - c.cap).toFixed(2)}` :
                      c.percent >= 80 ? `${c.percent}% used` : `${c.percent}% used`;

    return `
      <div class="cap-row">
        <div class="cap-info">
          <div class="cap-name">${c.category}</div>
          <div class="cap-detail">$${c.spent.toFixed(2)} of $${c.cap.toFixed(2)} · $${c.remaining.toFixed(2)} remaining</div>
        </div>
        <div style="flex:1;margin:0 16px">
          <div class="cap-track">
            <div class="cap-fill" style="width:${pct}%;background:${barColor}"></div>
          </div>
        </div>
        <div style="display:flex;align-items:center;gap:8px">
          <span class="cap-badge ${badgeCls}">${badgeTxt}</span>
          <button onclick="deleteCap('${c.category}')"
            style="background:none;border:none;cursor:pointer;color:var(--ink-light);font-size:13px" title="Remove cap">✕</button>
        </div>
      </div>`;
  }).join('');
}

async function setCap() {
  const category = document.getElementById('capCategory').value;
  const amount   = parseFloat(document.getElementById('capAmount').value);
  if (!category || isNaN(amount) || amount <= 0) return;

  try {
    await fetch('/api/caps', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ category, amount }),
    });
    document.getElementById('capAmount').value = '';
    loadCaps();
  } catch (e) { console.error(e); }
}

async function deleteCap(category) {
  await fetch(`/api/caps/${encodeURIComponent(category)}`, { method: 'DELETE' });
  loadCaps();
}

// ── EXPORT ───────────────────────────────────────────────────────────────────

function exportCSV(type) {
  const url = `/api/export/csv?year=${currentYear}&month=${currentMonth}&type=${type}`;
  const a   = document.createElement('a');
  a.href    = url;
  a.click();
}

function exportPDF() {
  const url = `/api/export/pdf?year=${currentYear}&month=${currentMonth}`;
  window.open(url, '_blank');
}

// ── BOOT ─────────────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
  applyMode();
  loadOverview();
  buildProj();

  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', e => {
    darkMode = e.matches;
    applyMode();
  });
});
