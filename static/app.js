const briefEl = document.getElementById('brief');
const outputEl = document.getElementById('output');
const emptyEl = document.getElementById('empty');
const scoreEl = document.getElementById('score');
const verdictLabelEl = document.getElementById('verdictLabel');
const verdictAdviceEl = document.getElementById('verdictAdvice');
const countsEl = document.getElementById('counts');
const axesEl = document.getElementById('axes');
const toastEl = document.getElementById('toast');
let lastResult = null;

function esc(value) {
  return String(value === null || value === undefined ? '' : value)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function toast(message) {
  toastEl.textContent = message;
  toastEl.hidden = false;
  clearTimeout(toastEl._timer);
  toastEl._timer = setTimeout(() => { toastEl.hidden = true; }, 2600);
}

function scoreColor(score) {
  if (score >= 85) return 'var(--good)';
  if (score >= 65) return 'var(--warn)';
  return 'var(--bad)';
}

async function loadSamples() {
  const picker = document.getElementById('samplePicker');
  try {
    const res = await fetch('/api/samples');
    const data = await res.json();
    (data.samples || []).forEach(s => {
      const opt = document.createElement('option');
      opt.value = s.id;
      opt.textContent = s.title;
      picker.appendChild(opt);
    });
  } catch (err) {
    console.error(err);
  }
}

async function loadProfiles() {
  const picker = document.getElementById('profile');
  try {
    const res = await fetch('/api/profiles');
    const data = await res.json();
    (data.profiles || []).forEach(p => {
      const opt = document.createElement('option');
      opt.value = p.id;
      opt.textContent = p.label;
      picker.appendChild(opt);
    });
  } catch (err) {
    console.error(err);
  }
}

async function analyze() {
  const brief = briefEl.value.trim();
  if (!brief) {
    toast('Paste a brief first.');
    return;
  }
  const profile = document.getElementById('profile').value || 'general';
  const btn = document.getElementById('analyzeBtn');
  btn.disabled = true;
  btn.textContent = 'Checking...';
  try {
    const res = await fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ brief: brief, profile: profile })
    });
    const data = await res.json();
    if (data.error) {
      toast(data.error);
      return;
    }
    lastResult = data;
    render(data);
  } catch (err) {
    toast('Could not run the check.');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Check the brief';
  }
}

function render(data) {
  emptyEl.hidden = true;
  outputEl.hidden = false;

  scoreEl.textContent = data.score;
  document.querySelector('.gauge').style.background =
    'conic-gradient(' + scoreColor(data.score) + ' ' + (data.score * 3.6) + 'deg, var(--line) 0deg)';
  verdictLabelEl.textContent = data.verdict_label;
  verdictAdviceEl.textContent = data.verdict_advice;

  countsEl.innerHTML = '';
  ['critical', 'high', 'medium', 'low', 'info'].forEach(sev => {
    const n = (data.counts && data.counts[sev]) || 0;
    if (!n) return;
    const span = document.createElement('span');
    span.className = 'pill ' + sev;
    span.textContent = n + ' ' + sev;
    countsEl.appendChild(span);
  });

  axesEl.innerHTML = '';
  Object.keys(data.axis_labels).forEach(axis => {
    const score = data.axis_scores[axis];
    const row = document.createElement('div');
    row.className = 'axisrow';
    row.innerHTML =
      '<div class="name">' + esc(data.axis_labels[axis]) + '</div>' +
      '<div class="bar"><div class="fill" style="width:' + score +
      '%;background:' + scoreColor(score) + '"></div></div>' +
      '<div class="val">' + score + '</div>';
    axesEl.appendChild(row);
  });

  renderFindings(data);
  renderFixPlan(data);
  renderRequirements(data);
  renderDeadlines(data);
  renderChecklist(data);
}

function renderFindings(data) {
  const box = document.getElementById('tab-findings');
  box.innerHTML = '';
  if (!data.findings.length) {
    box.innerHTML = '<p class="emptyrow">No findings. The brief holds together.</p>';
    return;
  }
  data.findings.forEach(f => {
    const div = document.createElement('div');
    div.className = 'finding ' + f.severity;
    let html = '<h3><span class="sev">' + esc(f.severity) + '</span>' +
      esc(f.title) + '</h3>';
    if (f.scope) html += '<p class="scope">' + esc(f.scope) + '</p>';
    html += '<p><b>Evidence:</b> ' + esc(f.evidence) + '</p>';
    html += '<p><b>Why it matters:</b> ' + esc(f.why) + '</p>';
    html += '<p class="fix"><b>Fix:</b> ' + esc(f.fix) + '</p>';
    div.innerHTML = html;
    box.appendChild(div);
  });
}

function renderFixPlan(data) {
  const box = document.getElementById('tab-fixplan');
  box.innerHTML = '';
  if (!data.fix_plan.length) {
    box.innerHTML = '<p class="emptyrow">Nothing to fix.</p>';
    return;
  }
  const table = document.createElement('table');
  table.innerHTML = '<thead><tr><th>#</th><th>Action</th><th>Axis</th>' +
    '<th>Points</th></tr></thead>';
  const tbody = document.createElement('tbody');
  data.fix_plan.forEach((fix, i) => {
    const tr = document.createElement('tr');
    tr.innerHTML = '<td>' + (i + 1) + '</td><td>' + esc(fix.action) +
      '</td><td>' + esc(fix.axis_label) + '</td><td>+' +
      fix.estimated_points + '</td>';
    tbody.appendChild(tr);
  });
  table.appendChild(tbody);
  box.appendChild(table);
}

function renderRequirements(data) {
  const box = document.getElementById('tab-requirements');
  box.innerHTML = '';
  if (!data.requirements.length) {
    box.innerHTML = '<p class="emptyrow">No destinations or transit stops to check.</p>';
    return;
  }
  const table = document.createElement('table');
  table.innerHTML = '<thead><tr><th>Traveller</th><th>Nationality</th>' +
    '<th>Country</th><th>Type</th><th>Requirement</th><th>Stay</th>' +
    '<th>Apply by</th></tr></thead>';
  const tbody = document.createElement('tbody');
  data.requirements.forEach(r => {
    const stay = r.stay_days !== null && r.stay_days !== undefined
      ? r.stay_days + 'd' : '-';
    const tr = document.createElement('tr');
    tr.innerHTML = '<td>' + esc(r.traveller) + '</td><td>' +
      esc(r.nationality) + '</td><td>' + esc(r.country_name) + '</td><td>' +
      esc(r.kind) + '</td><td>' + esc(r.requirement_label) + '</td><td>' +
      stay + '</td><td>' + esc(r.apply_by || '-') + '</td>';
    tbody.appendChild(tr);
  });
  table.appendChild(tbody);
  box.appendChild(table);
}

function renderDeadlines(data) {
  const box = document.getElementById('tab-deadlines');
  box.innerHTML = '';
  if (!data.deadlines.length) {
    box.innerHTML = '<p class="emptyrow">No deadlines to track.</p>';
    return;
  }
  data.deadlines.forEach(d => {
    const div = document.createElement('div');
    div.className = 'deadline';
    div.innerHTML = '<div class="when">' + esc(d.date) + '</div><div class="what">' +
      '<b>' + esc(d.label) + '</b><span>' + esc(d.detail) + '</span></div>';
    box.appendChild(div);
  });
}

function renderChecklist(data) {
  const box = document.getElementById('tab-checklist');
  box.innerHTML = '';
  if (!data.checklist.length) {
    box.innerHTML = '<p class="emptyrow">No checklist yet.</p>';
    return;
  }
  data.checklist.forEach(section => {
    const group = document.createElement('div');
    group.className = 'checkgroup';
    const head = document.createElement('h3');
    head.textContent = section.label;
    group.appendChild(head);
    section.items.forEach(item => {
      const label = document.createElement('label');
      label.className = 'checkitem';
      label.innerHTML = '<input type="checkbox"><span><span>' +
        esc(item.item) + '</span><br><span class="why">' + esc(item.reason) +
        '</span></span>';
      group.appendChild(label);
    });
    box.appendChild(group);
  });
}

async function doExport(fmt) {
  if (!lastResult) {
    toast('Run a check first.');
    return;
  }
  const res = await fetch('/api/export/' + fmt, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      brief: briefEl.value,
      profile: document.getElementById('profile').value || 'general'
    })
  });
  const text = await res.text();
  const blob = new Blob([text], { type: 'text/plain' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'visa-ready-brief.' + (fmt === 'markdown' ? 'md' : fmt);
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  toast('Exported.');
}

async function saveRun() {
  const res = await fetch('/api/runs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      brief: briefEl.value,
      profile: document.getElementById('profile').value || 'general'
    })
  });
  const data = await res.json();
  if (data.error) {
    toast(data.error);
    return;
  }
  toast('Saved to the run log.');
}

document.getElementById('analyzeBtn').addEventListener('click', analyze);
document.getElementById('saveBtn').addEventListener('click', saveRun);
document.getElementById('clearBtn').addEventListener('click', () => {
  briefEl.value = '';
  briefEl.focus();
});

document.getElementById('samplePicker').addEventListener('change', async e => {
  const id = e.target.value;
  if (!id) return;
  const res = await fetch('/api/samples/' + id);
  const sample = await res.json();
  briefEl.value = sample.brief;
  if (sample.profile) document.getElementById('profile').value = sample.profile;
  analyze();
  e.target.value = '';
});

document.querySelectorAll('[data-export]').forEach(btn => {
  btn.addEventListener('click', () => doExport(btn.dataset.export));
});

document.getElementById('tabs').addEventListener('click', e => {
  const btn = e.target.closest('.tab');
  if (!btn) return;
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  btn.classList.add('active');
  ['findings', 'fixplan', 'requirements', 'deadlines', 'checklist']
    .forEach(name => {
      document.getElementById('tab-' + name).hidden = name !== btn.dataset.tab;
    });
});

loadSamples();
loadProfiles();
