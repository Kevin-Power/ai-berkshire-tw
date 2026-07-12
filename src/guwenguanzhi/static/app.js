const number = new Intl.NumberFormat('zh-TW');

function setText(id, value) {
  document.querySelector(`#${id}`).textContent = value;
}

function signed(value) {
  if (value === null || value === undefined) return '—';
  const parsed = Number(value);
  return `${parsed > 0 ? '+' : ''}${parsed}`;
}

async function generateBrief() {
  const button = document.querySelector('#generate-brief');
  const loading = document.querySelector('#loading');
  const errorBox = document.querySelector('#error');
  const content = document.querySelector('#brief-content');
  button.disabled = true;
  loading.classList.remove('hidden');
  errorBox.classList.add('hidden');
  content.classList.add('hidden');
  try {
    const response = await fetch('/api/v1/market/brief', { method: 'POST' });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || '無法產生市場摘要');
    setText('brief-time', `${payload.market_date} · ${payload.provider}`);
    setText('securities', number.format(payload.securities));
    setText('advancers', number.format(payload.advancers));
    setText('decliners', number.format(payload.decliners));
    setText('volume', number.format(payload.total_volume));
    setText('run-id', payload.run_id);
    setText('disclaimer', payload.disclaimer);
    document.querySelector('#leaders').innerHTML = payload.leaders.map((row) => `
      <tr>
        <td>${row.symbol}</td><td>${row.name}</td><td>${row.close}</td>
        <td class="${Number(row.change) > 0 ? 'up' : Number(row.change) < 0 ? 'down' : ''}">${signed(row.change)}</td>
        <td>${number.format(row.volume)}</td><td><code>${row.evidence_id}</code></td>
      </tr>`).join('');
    content.classList.remove('hidden');
    content.scrollIntoView({ behavior: 'smooth', block: 'start' });
  } catch (error) {
    errorBox.textContent = error.message;
    errorBox.classList.remove('hidden');
  } finally {
    loading.classList.add('hidden');
    button.disabled = false;
  }
}

async function researchStock(event) {
  event.preventDefault();
  const symbol = document.querySelector('#symbol').value.trim();
  const button = event.currentTarget.querySelector('button');
  const errorBox = document.querySelector('#research-error');
  const result = document.querySelector('#research-result');
  button.disabled = true;
  errorBox.classList.add('hidden');
  result.classList.add('hidden');
  try {
    const response = await fetch(`/api/v1/research/${encodeURIComponent(symbol)}`, { method: 'POST' });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || '無法完成個股研究');
    setText('research-name', `${payload.symbol} ${payload.name}`);
    setText('decision', payload.decision.outcome);
    setText('rationale', payload.decision.rationale);
    setText('research-gaps', `資料缺口：${payload.decision.data_gaps.join('、')}`);
    document.querySelector('#findings').innerHTML = payload.findings
      .map((finding) => `<li><strong>${finding.agent}</strong>：${finding.claim}</li>`)
      .join('');
    result.classList.remove('hidden');
  } catch (error) {
    errorBox.textContent = error.message;
    errorBox.classList.remove('hidden');
  } finally {
    button.disabled = false;
  }
}

document.querySelector('#generate-brief').addEventListener('click', generateBrief);
document.querySelector('#research-form').addEventListener('submit', researchStock);
