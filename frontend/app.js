const state = {
  page: "dashboard",
  password: localStorage.getItem("adminPassword") || "",
  strategies: [],
  chart: {
    ticker: null,
    range: "1D",
    instance: null,
    indicators: {sma20: true, sma50: false, ema20: false, ema50: false, bollinger: false, volumeAvg20: false},
  },
};

const content = document.querySelector("#content");
const statusEl = document.querySelector("#status");
const login = document.querySelector("#login");
const appShell = document.querySelector("#app");

const RULE_CHOICES = [
  {value: "close", label: "Close price", kind: "metric"},
  {value: "open", label: "Open price", kind: "metric"},
  {value: "high", label: "High price", kind: "metric"},
  {value: "low", label: "Low price", kind: "metric"},
  {value: "volume", label: "Volume", kind: "metric"},
  {value: "volume_ratio", label: "Volume ratio", kind: "metric"},
  {value: "sma_20", label: "SMA 20", kind: "metric"},
  {value: "sma_50", label: "SMA 50", kind: "metric"},
  {value: "ema_20", label: "EMA 20", kind: "metric"},
  {value: "ema_50", label: "EMA 50", kind: "metric"},
  {value: "rsi_14", label: "RSI 14", kind: "metric"},
  {value: "macd", label: "MACD line", kind: "metric"},
  {value: "macd_signal", label: "MACD signal", kind: "metric"},
  {value: "macd_hist", label: "MACD histogram", kind: "metric"},
  {value: "bb_upper", label: "Bollinger upper", kind: "metric"},
  {value: "bb_middle", label: "Bollinger middle", kind: "metric"},
  {value: "bb_lower", label: "Bollinger lower", kind: "metric"},
  {value: "atr_14", label: "ATR 14", kind: "metric"},
  {value: "high_20", label: "20-period high", kind: "metric"},
  {value: "low_20", label: "20-period low", kind: "metric"},
  {value: "previous_high", label: "Previous high", kind: "metric"},
  {value: "previous_low", label: "Previous low", kind: "metric"},
  {value: "price_crosses_above_level", label: "Price crosses above level", kind: "pattern", valueLabel: "Level"},
  {value: "price_crosses_below_level", label: "Price crosses below level", kind: "pattern", valueLabel: "Level"},
  {value: "breakout_above_resistance", label: "Breakout above resistance", kind: "pattern", valueLabel: "Resistance"},
  {value: "breakdown_below_support", label: "Breakdown below support", kind: "pattern", valueLabel: "Support"},
  {value: "support_touch", label: "Support touch", kind: "pattern", valueLabel: "Support"},
  {value: "support_bounce", label: "Support bounce", kind: "pattern", valueLabel: "Support"},
  {value: "resistance_rejection", label: "Resistance rejection", kind: "pattern", valueLabel: "Resistance"},
  {value: "volume_spike", label: "Volume spike", kind: "pattern", valueLabel: "Multiplier", defaultValue: "1.5"},
  {value: "rsi_overbought", label: "RSI overbought", kind: "pattern", valueLabel: "Level", defaultValue: "70"},
  {value: "rsi_oversold", label: "RSI oversold", kind: "pattern", valueLabel: "Level", defaultValue: "30"},
  {value: "rsi_bullish", label: "RSI bullish", kind: "pattern", valueLabel: "Level", defaultValue: "50"},
  {value: "rsi_bearish", label: "RSI bearish", kind: "pattern", valueLabel: "Level", defaultValue: "50"},
  {value: "macd_bullish", label: "MACD bullish", kind: "pattern", noValue: true},
  {value: "macd_bearish", label: "MACD bearish", kind: "pattern", noValue: true},
  {value: "macd_bullish_cross", label: "MACD bullish cross", kind: "pattern", noValue: true},
  {value: "macd_bearish_cross", label: "MACD bearish cross", kind: "pattern", noValue: true},
  {value: "price_above_ema20", label: "Price above EMA 20", kind: "pattern", noValue: true},
  {value: "price_below_ema20", label: "Price below EMA 20", kind: "pattern", noValue: true},
  {value: "price_above_ema50", label: "Price above EMA 50", kind: "pattern", noValue: true},
  {value: "price_below_ema50", label: "Price below EMA 50", kind: "pattern", noValue: true},
  {value: "bollinger_upper_break", label: "Bollinger upper break", kind: "pattern", noValue: true},
  {value: "bollinger_lower_break", label: "Bollinger lower break", kind: "pattern", noValue: true},
  {value: "atr_expansion", label: "ATR expansion", kind: "pattern", valueLabel: "Multiplier", defaultValue: "1.2"},
];

const METRIC_VALUES = RULE_CHOICES.filter(choice => choice.kind === "metric").map(choice => choice.value);
const RULE_LABELS = Object.fromEntries(RULE_CHOICES.map(choice => [choice.value, choice.label]));
const CHART_RANGES = ["2H", "1D", "5D", "1M", "3M", "6M", "1Y"];
const CHART_INDICATORS = [
  {key: "sma20", label: "SMA 20"},
  {key: "sma50", label: "SMA 50"},
  {key: "ema20", label: "EMA 20"},
  {key: "ema50", label: "EMA 50"},
  {key: "bollinger", label: "Bollinger"},
  {key: "volumeAvg20", label: "Vol avg 20"},
];

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"}[char]));
}

function ruleChoiceOptions() {
  const metrics = RULE_CHOICES.filter(choice => choice.kind === "metric").map(choice => `<option value="${choice.value}">${choice.label}</option>`).join("");
  const patterns = RULE_CHOICES.filter(choice => choice.kind === "pattern").map(choice => `<option value="${choice.value}">${choice.label}</option>`).join("");
  return `<optgroup label="Prices and indicators">${metrics}</optgroup><optgroup label="Patterns">${patterns}</optgroup>`;
}

function compareValueOptions() {
  return METRIC_VALUES.map(value => `<option value="${value}">${RULE_LABELS[value]}</option>`).join("");
}

function headers() {
  return {"Content-Type": "application/json", "X-Admin-Password": state.password};
}

async function api(path, options = {}) {
  const res = await fetch(path, {...options, headers: {...headers(), ...(options.headers || {})}});
  if (res.status === 401) {
    localStorage.removeItem("adminPassword");
    login.hidden = false;
    appShell.hidden = true;
    throw new Error("Invalid admin password");
  }
  if (!res.ok) throw new Error(await res.text());
  return res.status === 204 ? null : res.json();
}

function setStatus(message, isError = false) {
  statusEl.textContent = message;
  statusEl.className = isError ? "error" : "";
}

function table(rows, columns) {
  return `<table><thead><tr>${columns.map(c => `<th>${c.label}</th>`).join("")}</tr></thead><tbody>${rows.map(row => `<tr>${columns.map(c => `<td>${c.render ? c.render(row) : row[c.key] ?? ""}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}

function valueSummary(rule) {
  if (!rule.value_json || Object.keys(rule.value_json).length === 0) return "";
  if (rule.operator === "between") return `${rule.value_json.min} to ${rule.value_json.max}`;
  const value = rule.value_json.value ?? rule.value_json.level ?? rule.value_json.support ?? rule.value_json.resistance ?? rule.value_json.multiplier;
  return RULE_LABELS[value] || value || "";
}

function lineData(source, values) {
  return values
    .map((value, index) => value == null ? null : {time: source[index].time, value})
    .filter(Boolean);
}

function simpleMovingAverage(values, period) {
  let sum = 0;
  return values.map((value, index) => {
    sum += value;
    if (index >= period) sum -= values[index - period];
    return index >= period - 1 ? sum / period : null;
  });
}

function exponentialMovingAverage(values, period) {
  const multiplier = 2 / (period + 1);
  let previous = null;
  return values.map(value => {
    previous = previous == null ? value : (value - previous) * multiplier + previous;
    return previous;
  });
}

function standardDeviation(values) {
  const mean = values.reduce((sum, value) => sum + value, 0) / values.length;
  const variance = values.reduce((sum, value) => sum + Math.pow(value - mean, 2), 0) / values.length;
  return Math.sqrt(variance);
}

function bollingerBands(values, period = 20, multiplier = 2) {
  return values.map((_, index) => {
    if (index < period - 1) return null;
    const windowValues = values.slice(index - period + 1, index + 1);
    const middle = windowValues.reduce((sum, value) => sum + value, 0) / period;
    const offset = standardDeviation(windowValues) * multiplier;
    return {upper: middle + offset, middle, lower: middle - offset};
  });
}

function ruleSummary(rule) {
  const label = RULE_LABELS[rule.indicator] || rule.indicator;
  if (rule.operator === "is_true") return label;
  return `${label} ${rule.operator} ${valueSummary(rule)}`;
}

async function dashboard() {
  const [summary, settings, watchlist] = await Promise.all([api("/dashboard-summary"), api("/settings"), api("/watchlist")]);
  content.innerHTML = `
    <h1>Dashboard</h1>
    <div class="grid">
      <div class="metric">Latest run<strong>${summary.latest_run || "Never"}</strong></div>
      <div class="metric">Active tickers<strong>${watchlist.filter(w => w.active).length}</strong></div>
      <div class="metric">Telegram<strong>${settings.telegram_enabled ? "Enabled" : "Disabled"}</strong></div>
      <div class="metric">Latest alert<strong>${summary.latest_alert_status || "None"}</strong></div>
    </div>
    <h2>Latest signals</h2>
    ${table(summary.latest_signals, [
      {label: "Ticker", key: "ticker"},
      {label: "Type", render: r => `<span class="pill ${r.signal_type}">${r.signal_type}</span>`},
      {label: "Confidence", render: r => `${r.confidence}%`},
      {label: "Price", key: "price"},
      {label: "Created", key: "created_at"},
    ])}
  `;
}

async function watchlist() {
  const rows = await api("/watchlist");
  if (!state.chart.ticker && rows.length) state.chart.ticker = rows[0].ticker;
  content.innerHTML = `
    <h1>Watchlist</h1>
    <form id="watchForm" class="panel row">
      <input name="ticker" placeholder="Ticker" required />
      <input name="exchange" placeholder="Exchange" />
      <select name="asset_type"><option>stock</option></select>
      <button>Add ticker</button>
    </form>
    ${table(rows, [
      {label: "Ticker", key: "ticker"},
      {label: "Exchange", key: "exchange"},
      {label: "Type", key: "asset_type"},
      {label: "Active", render: r => r.active ? "Yes" : "No"},
      {label: "Actions", render: r => `<button data-chart="${r.ticker}">Chart</button> <button data-toggle="${r.id}">${r.active ? "Deactivate" : "Activate"}</button> <button data-delete="${r.id}">Delete</button>`},
    ])}
    <section class="chart-shell">
      <div class="chart-head">
        <div>
          <h2>${state.chart.ticker ? `${esc(state.chart.ticker)} Chart` : "Watchlist Chart"}</h2>
          <div id="chartMeta" class="chart-meta">Candlesticks and volume from Alpaca when available.</div>
        </div>
        <div class="chart-actions">
          <select id="chartTicker" ${rows.length ? "" : "disabled"}>
            ${rows.map(row => `<option value="${esc(row.ticker)}" ${row.ticker === state.chart.ticker ? "selected" : ""}>${esc(row.ticker)}</option>`).join("")}
          </select>
          <div class="segmented">
            ${CHART_RANGES.map(range => `<button type="button" data-range="${range}" class="${range === state.chart.range ? "active" : ""}">${range}</button>`).join("")}
          </div>
        </div>
      </div>
      <div class="indicator-bar">
        ${CHART_INDICATORS.map(indicator => `
          <label>
            <input type="checkbox" data-indicator="${indicator.key}" ${state.chart.indicators[indicator.key] ? "checked" : ""} />
            ${indicator.label}
          </label>
        `).join("")}
      </div>
      <div id="chart" class="chart-canvas"></div>
    </section>
  `;
  document.querySelector("#watchForm").onsubmit = async event => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.target));
    data.active = true;
    await api("/watchlist", {method: "POST", body: JSON.stringify(data)});
    render();
  };
  document.querySelectorAll("[data-toggle]").forEach(btn => btn.onclick = async () => {
    const row = rows.find(r => r.id == btn.dataset.toggle);
    await api(`/watchlist/${row.id}`, {method: "PUT", body: JSON.stringify({active: !row.active})});
    render();
  });
  document.querySelectorAll("[data-delete]").forEach(btn => btn.onclick = async () => {
    await api(`/watchlist/${btn.dataset.delete}`, {method: "DELETE"});
    if (state.chart.ticker === rows.find(row => row.id == btn.dataset.delete)?.ticker) state.chart.ticker = null;
    render();
  });
  document.querySelectorAll("[data-chart]").forEach(btn => btn.onclick = () => {
    state.chart.ticker = btn.dataset.chart;
    renderWatchChart();
  });
  const tickerSelect = document.querySelector("#chartTicker");
  if (tickerSelect) {
    tickerSelect.onchange = () => {
      state.chart.ticker = tickerSelect.value;
      renderWatchChart();
    };
  }
  document.querySelectorAll("[data-range]").forEach(btn => btn.onclick = () => {
    state.chart.range = btn.dataset.range;
    document.querySelectorAll("[data-range]").forEach(item => item.classList.toggle("active", item.dataset.range === state.chart.range));
    renderWatchChart();
  });
  document.querySelectorAll("[data-indicator]").forEach(input => input.onchange = () => {
    state.chart.indicators[input.dataset.indicator] = input.checked;
    renderWatchChart();
  });
  await renderWatchChart();
}

async function renderWatchChart() {
  const chartEl = document.querySelector("#chart");
  const metaEl = document.querySelector("#chartMeta");
  if (!chartEl || !metaEl) return;
  if (!state.chart.ticker) {
    chartEl.innerHTML = `<div class="empty">Add a ticker to see its chart.</div>`;
    metaEl.textContent = "Candlesticks and volume from Alpaca when available.";
    return;
  }
  if (!window.LightweightCharts) {
    chartEl.innerHTML = `<div class="empty">Chart library could not load. Check your browser network access.</div>`;
    return;
  }
  chartEl.innerHTML = `<div class="loading">Loading ${esc(state.chart.ticker)}...</div>`;
  try {
    const data = await api(`/watchlist/${encodeURIComponent(state.chart.ticker)}/bars?range=${encodeURIComponent(state.chart.range)}`);
    const candles = data.bars.map(bar => ({
      time: Math.floor(new Date(bar.time).getTime() / 1000),
      open: Number(bar.open),
      high: Number(bar.high),
      low: Number(bar.low),
      close: Number(bar.close),
    }));
    const volume = data.bars.map(bar => ({
      time: Math.floor(new Date(bar.time).getTime() / 1000),
      value: Number(bar.volume),
      color: Number(bar.close) >= Number(bar.open) ? "rgba(15, 118, 110, 0.35)" : "rgba(180, 35, 24, 0.35)",
    }));
    const closeValues = candles.map(bar => bar.close);
    const volumeValues = volume.map(bar => bar.value);
    if (state.chart.instance) {
      state.chart.instance.remove();
      state.chart.instance = null;
    }
    chartEl.innerHTML = "";
    if (!candles.length) {
      chartEl.innerHTML = `<div class="empty">No bars returned for ${esc(data.ticker)} in this range.</div>`;
      metaEl.textContent = `${data.range} uses ${data.timeframe} bars.`;
      return;
    }
    const chart = LightweightCharts.createChart(chartEl, {
      height: 460,
      layout: {background: {color: "#ffffff"}, textColor: "#172026"},
      grid: {vertLines: {color: "#eef2f4"}, horzLines: {color: "#eef2f4"}},
      rightPriceScale: {borderColor: "#d9e0e5"},
      timeScale: {borderColor: "#d9e0e5", timeVisible: ["2H", "1D", "5D", "1M"].includes(data.range)},
      crosshair: {mode: LightweightCharts.CrosshairMode.Normal},
    });
    const candleSeries = chart.addCandlestickSeries({
      upColor: "#0f766e",
      downColor: "#b42318",
      borderUpColor: "#0f766e",
      borderDownColor: "#b42318",
      wickUpColor: "#0f766e",
      wickDownColor: "#b42318",
    });
    candleSeries.setData(candles);
    const volumeSeries = chart.addHistogramSeries({priceFormat: {type: "volume"}, priceScaleId: ""});
    volumeSeries.setData(volume);
    chart.priceScale("").applyOptions({scaleMargins: {top: 0.82, bottom: 0}});
    if (state.chart.indicators.sma20) {
      chart.addLineSeries({color: "#2563eb", lineWidth: 2, priceLineVisible: false, lastValueVisible: false}).setData(lineData(candles, simpleMovingAverage(closeValues, 20)));
    }
    if (state.chart.indicators.sma50) {
      chart.addLineSeries({color: "#7c3aed", lineWidth: 2, priceLineVisible: false, lastValueVisible: false}).setData(lineData(candles, simpleMovingAverage(closeValues, 50)));
    }
    if (state.chart.indicators.ema20) {
      chart.addLineSeries({color: "#f59e0b", lineWidth: 2, priceLineVisible: false, lastValueVisible: false}).setData(lineData(candles, exponentialMovingAverage(closeValues, 20)));
    }
    if (state.chart.indicators.ema50) {
      chart.addLineSeries({color: "#db2777", lineWidth: 2, priceLineVisible: false, lastValueVisible: false}).setData(lineData(candles, exponentialMovingAverage(closeValues, 50)));
    }
    if (state.chart.indicators.bollinger) {
      const bands = bollingerBands(closeValues);
      chart.addLineSeries({color: "#64748b", lineWidth: 1, lineStyle: LightweightCharts.LineStyle.Dashed, priceLineVisible: false, lastValueVisible: false}).setData(lineData(candles, bands.map(band => band?.upper)));
      chart.addLineSeries({color: "#94a3b8", lineWidth: 1, priceLineVisible: false, lastValueVisible: false}).setData(lineData(candles, bands.map(band => band?.middle)));
      chart.addLineSeries({color: "#64748b", lineWidth: 1, lineStyle: LightweightCharts.LineStyle.Dashed, priceLineVisible: false, lastValueVisible: false}).setData(lineData(candles, bands.map(band => band?.lower)));
    }
    if (state.chart.indicators.volumeAvg20) {
      chart.addLineSeries({color: "#0891b2", lineWidth: 2, priceScaleId: "", priceLineVisible: false, lastValueVisible: false}).setData(lineData(volume, simpleMovingAverage(volumeValues, 20)));
    }
    chart.timeScale().fitContent();
    state.chart.instance = chart;
    const activeIndicators = CHART_INDICATORS.filter(indicator => state.chart.indicators[indicator.key]).map(indicator => indicator.label).join(", ");
    metaEl.textContent = `${data.range} view | ${data.timeframe} candles | ${data.bars.length} bars${activeIndicators ? ` | ${activeIndicators}` : ""}`;
    const resize = () => chart.applyOptions({width: chartEl.clientWidth});
    resize();
    window.onresize = resize;
  } catch (err) {
    chartEl.innerHTML = `<div class="empty">${esc(err.message)}</div>`;
  }
}

async function strategies() {
  state.strategies = await api("/strategies");
  content.innerHTML = `
    <h1>Strategies</h1>
    <form id="strategyForm" class="panel row">
      <input name="name" placeholder="Name" required />
      <input name="ticker_scope" placeholder="Ticker or ALL" />
      <input name="timeframe" value="5Min" />
      <input name="min_confidence" type="number" value="70" />
      <input name="cooldown_minutes" type="number" value="60" />
      <button>Create</button>
    </form>
    ${table(state.strategies, [
      {label: "Name", key: "name"},
      {label: "Scope", render: r => r.ticker_scope || "ALL"},
      {label: "Timeframe", key: "timeframe"},
      {label: "Active", render: r => r.active ? "Yes" : "No"},
      {label: "Actions", render: r => `<button data-edit="${r.id}">Builder</button> <button data-delete="${r.id}">Delete</button>`},
    ])}
    <div id="builder"></div>
  `;
  document.querySelector("#strategyForm").onsubmit = async event => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.target));
    data.min_confidence = Number(data.min_confidence);
    data.cooldown_minutes = Number(data.cooldown_minutes);
    data.active = true;
    await api("/strategies", {method: "POST", body: JSON.stringify(data)});
    render();
  };
  document.querySelectorAll("[data-edit]").forEach(btn => btn.onclick = () => builder(btn.dataset.edit));
  document.querySelectorAll("[data-delete]").forEach(btn => btn.onclick = async () => {
    await api(`/strategies/${btn.dataset.delete}`, {method: "DELETE"});
    render();
  });
}

async function builder(id) {
  const strategy = await api(`/strategies/${id}`);
  const groupedRules = ["RISK", "SELL", "BUY", "WATCH"].map(side => ({side, rules: strategy.rules.filter(rule => rule.side === side)}));
  document.querySelector("#builder").innerHTML = `
    <h2>Strategy Builder: ${strategy.name}</h2>
    <form id="ruleForm" class="panel rule-form">
      <label>Signal
        <select name="side"><option>BUY</option><option>SELL</option><option>WATCH</option><option>RISK</option></select>
      </label>
      <label>Condition
        <select name="indicator" id="ruleIndicator">${ruleChoiceOptions()}</select>
      </label>
      <label id="operatorWrap">Operator
        <select name="operator" id="ruleOperator">
          <option value=">">Above</option>
          <option value=">=">At or above</option>
          <option value="<">Below</option>
          <option value="<=">At or below</option>
          <option value="between">Between</option>
          <option value="eq">Equals</option>
        </select>
      </label>
      <label id="valueWrap">Value
        <input name="value" id="ruleValue" placeholder="1200" />
      </label>
      <label id="compareWrap">Compare to
        <select name="compare_to" id="compareTo">
          <option value="number">Number / level</option>
          ${compareValueOptions()}
        </select>
      </label>
      <label>Weight
        <input name="weight" type="number" min="0" value="1" />
      </label>
      <label class="check"><input name="required" type="checkbox" /> Required</label>
      <button>Add rule</button>
    </form>
    <div class="rule-groups">
      ${groupedRules.map(group => `
        <section class="rule-group">
          <div class="rule-group-title"><span class="pill ${group.side}">${group.side}</span><strong>${group.rules.length} rules</strong></div>
          ${group.rules.length ? table(group.rules, [
            {label: "Condition", render: r => esc(ruleSummary(r))},
            {label: "Required", render: r => r.required ? "Yes" : "No"},
            {label: "Weight", key: "weight"},
            {label: "", render: r => `<button data-rule-delete="${r.id}">Delete</button>`},
          ]) : `<div class="empty">No ${group.side} rules yet.</div>`}
        </section>
      `).join("")}
    </div>
  `;
  const indicatorEl = document.querySelector("#ruleIndicator");
  const operatorEl = document.querySelector("#ruleOperator");
  const operatorWrap = document.querySelector("#operatorWrap");
  const valueWrap = document.querySelector("#valueWrap");
  const valueEl = document.querySelector("#ruleValue");
  const compareWrap = document.querySelector("#compareWrap");
  const compareTo = document.querySelector("#compareTo");
  const syncRuleForm = () => {
    const choice = RULE_CHOICES.find(item => item.value === indicatorEl.value);
    const isPattern = choice?.kind === "pattern";
    operatorWrap.hidden = isPattern;
    compareWrap.hidden = isPattern || operatorEl.value === "between";
    valueWrap.hidden = Boolean(choice?.noValue);
    valueEl.required = !choice?.noValue;
    valueEl.placeholder = choice?.valueLabel || (operatorEl.value === "between" ? "55,75" : "1200");
    if (choice?.defaultValue && !valueEl.value) valueEl.value = choice.defaultValue;
    if (choice?.noValue) valueEl.value = "";
  };
  indicatorEl.onchange = syncRuleForm;
  operatorEl.onchange = syncRuleForm;
  syncRuleForm();
  document.querySelector("#ruleForm").onsubmit = async event => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.target));
    const choice = RULE_CHOICES.find(item => item.value === data.indicator);
    data.weight = Number(data.weight);
    data.required = Boolean(data.required);
    if (choice?.kind === "pattern") {
      data.operator = "is_true";
      if (choice.noValue) {
        data.value_json = {};
      } else {
        const key = choice.valueLabel?.toLowerCase() || "value";
        data.value_json = {[key]: data.value};
      }
    } else if (data.compare_to && data.compare_to !== "number") {
      data.value_json = {value: data.compare_to};
    } else {
      data.value_json = data.operator === "between"
        ? {min: data.value.split(",")[0]?.trim(), max: data.value.split(",")[1]?.trim()}
        : {value: data.value};
    }
    delete data.value;
    delete data.compare_to;
    await api(`/strategies/${id}/rules`, {method: "POST", body: JSON.stringify(data)});
    builder(id);
  };
  document.querySelectorAll("[data-rule-delete]").forEach(btn => btn.onclick = async () => {
    await api(`/strategy-rules/${btn.dataset.ruleDelete}`, {method: "DELETE"});
    builder(id);
  });
}

async function signals() {
  const rows = await api("/signals");
  const logs = await api("/alert-logs");
  content.innerHTML = `
    <h1>Signals</h1>
    ${table(rows, [
      {label: "Ticker", key: "ticker"},
      {label: "Type", render: r => `<span class="pill ${r.signal_type}">${r.signal_type}</span>`},
      {label: "Confidence", render: r => `${r.confidence}%`},
      {label: "Price", key: "price"},
      {label: "Telegram", render: r => r.sent_to_telegram ? "Sent" : "No"},
      {label: "Time", key: "created_at"},
    ])}
    <h2>Alert logs</h2>
    ${table(logs, [
      {label: "Status", key: "status"},
      {label: "Message", key: "message"},
      {label: "Error", key: "error_message"},
      {label: "Sent at", key: "sent_at"},
    ])}
  `;
}

async function settings() {
  const s = await api("/settings");
  const chatLocked = Boolean(s.telegram_chat_id_locked);
  content.innerHTML = `
    <h1>Settings</h1>
    <form id="settingsForm" class="panel row">
      <input name="telegram_chat_id" placeholder="Telegram chat ID" value="${s.telegram_chat_id || ""}" ${chatLocked ? "readonly" : ""} />
      <label><input name="telegram_enabled" type="checkbox" ${s.telegram_enabled ? "checked" : ""} /> Telegram</label>
      <label><input name="alerts_enabled" type="checkbox" ${s.alerts_enabled ? "checked" : ""} /> Alerts</label>
      <label><input name="watch_alerts_enabled" type="checkbox" ${s.watch_alerts_enabled ? "checked" : ""} /> WATCH alerts</label>
      <input name="default_timeframe" value="${s.default_timeframe}" />
      <input name="alpaca_feed" value="${s.alpaca_feed}" />
      <button>Save</button>
      <button type="button" id="testTelegram">Test Telegram</button>
    </form>
  `;
  document.querySelector("#settingsForm").onsubmit = async event => {
    event.preventDefault();
    const form = new FormData(event.target);
    const data = {
      telegram_chat_id: chatLocked ? s.telegram_chat_id : form.get("telegram_chat_id") || null,
      telegram_enabled: form.has("telegram_enabled"),
      alerts_enabled: form.has("alerts_enabled"),
      watch_alerts_enabled: form.has("watch_alerts_enabled"),
      default_timeframe: form.get("default_timeframe"),
      market_data_source: "alpaca",
      alpaca_feed: form.get("alpaca_feed"),
    };
    await api("/settings", {method: "PUT", body: JSON.stringify(data)});
    setStatus("Settings saved");
  };
  document.querySelector("#testTelegram").onclick = async () => {
    await api("/settings/test-telegram", {method: "POST", body: "{}"});
    setStatus("Test message sent");
  };
}

const renderers = {dashboard, watchlist, strategies, signals, settings};

async function render() {
  try {
    setStatus("");
    await renderers[state.page]();
  } catch (err) {
    setStatus(err.message, true);
  }
}

document.querySelector("#loginForm").onsubmit = async event => {
  event.preventDefault();
  state.password = document.querySelector("#adminPassword").value;
  localStorage.setItem("adminPassword", state.password);
  login.hidden = true;
  appShell.hidden = false;
  await render();
};

document.querySelectorAll("nav button").forEach(button => button.onclick = () => {
  state.page = button.dataset.page;
  render();
});

document.querySelector("#runScan").onclick = async () => {
  setStatus("Running scan...");
  try {
    const result = await api("/worker/run-once", {method: "POST", body: "{}"});
    setStatus(`Scan done: ${result.signals} signals, ${result.alerts_sent} alerts sent`);
    render();
  } catch (err) {
    setStatus(err.message, true);
  }
};

if (state.password) {
  login.hidden = true;
  appShell.hidden = false;
  render();
}
