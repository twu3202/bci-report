// Strictly CSP-safe client-side JSON manifest validator for /methods/protocol-audit/.
// Runs 100% locally in the browser with zero network requests and zero inline styles.

interface WindowRow {
  id?: string;
  participant?: string | number;
  recording?: string | number;
  start_sample?: number;
  stop_sample?: number;
  decision_sample?: number;
  read_stop_sample?: number | null;
  label?: string | number;
}

interface ProtocolManifest {
  schema?: string;
  dataset?: string;
  profile?: string;
  clock?: string;
  reset_at?: string;
  update_order?: string;
  windows?: WindowRow[];
}

function initProtocolAuditInspector(): void {
  const root = document.querySelector<HTMLElement>('[data-pa-inspector]');
  if (!root) return;
  const zh = root.dataset.paLocale === 'zh';
  const textarea = root.querySelector<HTMLTextAreaElement>('[data-pa-input]');
  const runBtn = root.querySelector<HTMLButtonElement>('[data-pa-run]');
  const loadBtn = root.querySelector<HTMLButtonElement>('[data-pa-load-example]');
  const summaryEl = root.querySelector<HTMLElement>('[data-pa-summary]');
  const tbody = root.querySelector<HTMLTableSectionElement>('[data-pa-rows]');
  const exampleEl = root.querySelector<HTMLScriptElement>('script[data-pa-example]');
  if (!textarea || !runBtn || !summaryEl || !tbody) return;

  function renderReport(): void {
    tbody.textContent = '';
    let doc: ProtocolManifest;
    try {
      doc = JSON.parse(textarea.value) as ProtocolManifest;
    } catch {
      summaryEl.textContent = zh
        ? 'JSON 解析失败：请检查语法或点击“载入合成示例”。'
        : 'Invalid JSON: check syntax or click "Load synthetic example".';
      summaryEl.className = 'pa-summary is-fail';
      return;
    }

    const wins = Array.isArray(doc.windows) ? doc.windows : [];
    if (!wins.length) {
      summaryEl.textContent = zh
        ? '清单中未找到非空的 windows 数组。'
        : 'No non-empty "windows" array found in manifest.';
      summaryEl.className = 'pa-summary is-fail';
      return;
    }

    let lookaheadCount = 0;
    let unknownReadCount = 0;
    let endPastDecisionCount = 0;
    let cleanCount = 0;
    const participants = new Set<string>();

    for (let i = 0; i < wins.length; i++) {
      const w = wins[i];
      if (w.participant !== undefined && w.participant !== null) participants.add(String(w.participant));
      const stop = typeof w.stop_sample === 'number' ? w.stop_sample : null;
      const dec = typeof w.decision_sample === 'number' ? w.decision_sample : null;
      const readStop = typeof w.read_stop_sample === 'number' ? w.read_stop_sample : null;

      let statusText = zh ? '合规（因果）' : 'Causal OK';
      let statusCls = 'is-ok';

      if (dec === null || stop === null) {
        statusText = zh ? '缺少窗结束或决策时刻' : 'Missing stop/decision';
        statusCls = 'is-warn';
      } else if (stop > dec) {
        endPastDecisionCount++;
        statusText = zh ? `窗尾超出决策时刻 (+${stop - dec})` : `Window end > decision (+${stop - dec})`;
        statusCls = 'is-bad';
      } else if (readStop === null) {
        unknownReadCount++;
        statusText = zh ? '预处理读取范围未知' : 'Unknown read stop';
        statusCls = 'is-warn';
      } else if (readStop > dec) {
        lookaheadCount++;
        statusText = zh ? `决策后前瞻读取 (+${readStop - dec} 样本)` : `Post-decision lookahead (+${readStop - dec} samples)`;
        statusCls = 'is-bad';
      } else {
        cleanCount++;
      }

      const tr = document.createElement('tr');
      const cells = [
        String(w.id ?? `#${i + 1}`),
        `${w.participant ?? '—'} / ${w.recording ?? '—'}`,
        `${w.start_sample ?? '—'}–${stop ?? '—'}`,
        `${dec ?? '—'}`,
        readStop === null ? (zh ? '未知' : 'unknown') : String(readStop),
        statusText,
      ];
      cells.forEach((txt, ci) => {
        const td = document.createElement(ci === 0 ? 'th' : 'td');
        if (ci === 0) td.setAttribute('scope', 'row');
        if (ci === 5) td.className = `pa-badge ${statusCls}`;
        td.textContent = txt;
        tr.append(td);
      });
      tbody.append(tr);
    }

    const hasViolation = lookaheadCount > 0 || endPastDecisionCount > 0;
    const singleParticipant = participants.size <= 1;
    summaryEl.className = hasViolation ? 'pa-summary is-fail' : unknownReadCount > 0 ? 'pa-summary is-warn' : 'pa-summary is-ok';
    const parts = zh
      ? [
          `共检查 ${wins.length} 个窗（${participants.size} 名被试）`,
          `前瞻泄露 ${lookaheadCount}`,
          `窗尾越界 ${endPastDecisionCount}`,
          `未知读取 ${unknownReadCount}`,
          `因果合规 ${cleanCount}`,
          ...(singleParticipant ? ['提示：被试数 ≤ 1，不能用于跨人聚合分数发布'] : []),
        ]
      : [
          `Checked ${wins.length} windows (${participants.size} participants)`,
          `lookahead reads: ${lookaheadCount}`,
          `end > decision: ${endPastDecisionCount}`,
          `unknown reads: ${unknownReadCount}`,
          `causal OK: ${cleanCount}`,
          ...(singleParticipant ? ['Note: ≤ 1 participant — cannot be published as a cohort aggregate'] : []),
        ];
    summaryEl.textContent = parts.join(' · ');
  }

  loadBtn?.addEventListener('click', () => {
    if (exampleEl?.textContent) {
      textarea.value = exampleEl.textContent.trim();
      renderReport();
    }
  });
  runBtn.addEventListener('click', renderReport);
  root.hidden = false;
  if (exampleEl?.textContent && !textarea.value.trim()) {
    textarea.value = exampleEl.textContent.trim();
    renderReport();
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initProtocolAuditInspector);
} else {
  initProtocolAuditInspector();
}
