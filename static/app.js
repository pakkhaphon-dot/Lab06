// Show only the fields used by the selected Lab 3 analytical mode.
const modeSelect = document.getElementById('mode');
const biasForm = document.getElementById('bias-form');

function updateFields() {
  if (!modeSelect) return;
  document.querySelectorAll('[data-only]').forEach(function (group) {
    const visible = group.dataset.only.split(' ').includes(modeSelect.value);
    group.hidden = !visible;
    group.querySelectorAll('input').forEach(function (input) { input.disabled = !visible; });
  });
}
if (modeSelect) {
  modeSelect.addEventListener('change', updateFields);
  updateFields();
}

// Mode links carry the current values so switching circuits keeps the inputs.
const modeLinks = Array.from(document.querySelectorAll('.mode-links a'));
const biasInputs = biasForm ? Array.from(biasForm.querySelectorAll('input[name]')) : [];
const simForm = document.getElementById('sim-form');
const mirrors = simForm
  ? Array.from(simForm.querySelectorAll('input[type="hidden"]'))
  : [];

function syncLinksAndMirrors() {
  modeLinks.forEach(function (link) {
    const url = new URL(link.href, window.location.href);
    biasInputs.forEach(function (input) { url.searchParams.set(input.name, input.value); });
    link.href = url.pathname + url.search;
  });
  mirrors.forEach(function (mirror) {
    const source = biasInputs.find(function (input) { return input.name === mirror.name; });
    if (source) mirror.value = source.value;
  });
}
biasInputs.forEach(function (input) { input.addEventListener('input', syncLinksAndMirrors); });
syncLinksAndMirrors();

// The request is synchronous, but the user still gets a visible Running state.
const engineAvailable = document.querySelector('.engine-badge.ok') !== null;

if (simForm) {
  const button = document.getElementById('run-btn');
  const status = document.getElementById('sim-status');
  simForm.addEventListener('submit', function () {
    if (!engineAvailable) return;
    if (button) { button.disabled = true; button.textContent = 'Running…'; }
    if (status) {
      status.className = 'status-bar running';
      status.textContent = 'Running · กำลังสร้าง netlist และรัน ngspice …';
    }
  });
}
