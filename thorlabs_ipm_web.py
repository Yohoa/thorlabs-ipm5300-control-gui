import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from thorlabs_ipm import (
    AVERAGE_TIME_OPTIONS,
    DEFAULT_AVERAGE_TIME_MS,
    DEFAULT_CARD,
    DEFAULT_HOST,
    DEFAULT_PORT,
    DEFAULT_WAVELENGTH_NM,
    IpmClient,
    closest_average_time_option,
)


APP_VERSION = "1.3"


INDEX_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>IPM5300 Polarimeter v__APP_VERSION__</title>
  <script type="importmap">
    {
      "imports": {
        "three": "https://unpkg.com/three@0.160.0/build/three.module.js"
      }
    }
  </script>
  <style>
    :root {
      --bg: #e9ebee;
      --panel: #f7f7f7;
      --line: #b9bec6;
      --line-dark: #6f7682;
      --text: #18202a;
      --muted: #5e6875;
      --accent: #008dde;
      --accent-2: #0b57a3;
      --good: #23a455;
      --warn: #c57a00;
      --bad: #b22626;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--text);
      font-family: "Segoe UI", Arial, sans-serif;
      font-size: 14px;
    }

    header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      padding: 10px 14px;
      border-bottom: 2px solid #8a9098;
      background: #f5f6f7;
    }

    h1 {
      margin: 0;
      font-size: 16px;
      font-weight: 600;
    }

    .version-badge {
      display: inline-block;
      margin-left: 8px;
      padding: 1px 6px;
      border: 1px solid #aab2bd;
      border-radius: 4px;
      background: #fff;
      color: var(--muted);
      font-size: 12px;
      font-weight: 500;
      vertical-align: 1px;
    }

    .status {
      display: flex;
      align-items: center;
      gap: 8px;
      color: var(--muted);
      white-space: nowrap;
    }

    .dot {
      width: 10px;
      height: 10px;
      border-radius: 999px;
      background: var(--bad);
      box-shadow: 0 0 0 1px #7d1d1d inset;
    }

    .dot.connected {
      background: var(--good);
      box-shadow: 0 0 0 1px #126d34 inset;
    }

    main {
      display: grid;
      grid-template-columns: 1.15fr 0.72fr 1.05fr;
      grid-template-rows: minmax(410px, 54vh) auto;
      gap: 12px;
      padding: 12px;
    }

    fieldset {
      border: 1px solid var(--line);
      background: var(--panel);
      margin: 0;
      padding: 12px;
      min-width: 0;
    }

    legend {
      padding: 0 7px;
      color: #233142;
      font-weight: 600;
    }

    canvas {
      display: block;
      width: 100%;
      height: 100%;
      background: #fff;
      border: 1px solid #d8dce2;
    }

    .sphere-host {
      position: relative;
      width: 100%;
      height: 100%;
      min-height: 320px;
    }

    #threeSphere {
      position: absolute;
      inset: 0;
      display: block;
      background: #fff;
      border: 1px solid #d8dce2;
      overflow: hidden;
      cursor: grab;
      touch-action: none;
    }

    #threeSphere:active {
      cursor: grabbing;
    }

    .sphere-overlay {
      position: absolute;
      left: 10px;
      top: 8px;
      z-index: 2;
      pointer-events: none;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.35;
      background: rgba(255, 255, 255, 0.72);
      padding: 4px 6px;
      border-radius: 4px;
    }

    .sphere-error {
      display: grid;
      place-items: center;
      width: 100%;
      height: 100%;
      padding: 18px;
      color: var(--bad);
      text-align: center;
      font-size: 13px;
    }

    .sphere-panel,
    .ellipse-panel {
      min-height: 340px;
    }

    .gauge-panel {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
      align-items: stretch;
    }

    .gauge {
      display: grid;
      grid-template-rows: auto 1fr auto;
      justify-items: center;
      gap: 8px;
      min-height: 360px;
    }

    .gauge-title {
      font-size: 18px;
      font-weight: 600;
    }

    .bar-wrap {
      position: relative;
      width: 58px;
      height: 100%;
      min-height: 260px;
      border-left: 2px solid #30343a;
      border-right: 2px solid #30343a;
      background: #eef1f4;
    }

    .bar-fill {
      position: absolute;
      left: 0;
      right: 0;
      bottom: 0;
      height: 0%;
      background: var(--accent);
      border-top: 1px solid var(--accent-2);
    }

    .ticks {
      position: absolute;
      inset: 0;
      pointer-events: none;
      font-size: 12px;
      color: #24303d;
    }

    .tick {
      position: absolute;
      left: -36px;
      width: 30px;
      text-align: right;
      transform: translateY(50%);
    }

    .readout {
      width: 88px;
      padding: 3px 7px;
      border: 2px inset #d9d9d9;
      background: #fff;
      font-size: 18px;
      text-align: right;
      font-variant-numeric: tabular-nums;
    }

    .settings {
      grid-column: 1 / 3;
      display: grid;
      grid-template-columns: 190px 1fr;
      gap: 14px;
    }

    .button-column {
      display: grid;
      align-content: start;
      gap: 8px;
    }

    .button-column button {
      width: 100%;
    }

    .form-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(120px, 1fr));
      gap: 10px 14px;
      align-items: end;
    }

    .settings-main {
      display: grid;
      gap: 12px;
    }

    .settings-panel {
      min-width: 0;
      padding-top: 2px;
    }

    .settings-panel-title {
      margin-bottom: 8px;
      color: #233142;
      font-weight: 600;
    }

    .config-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(120px, 1fr));
      gap: 8px 14px;
      padding-bottom: 10px;
      border-bottom: 1px solid #c7cdd5;
    }

    .config-item {
      min-width: 0;
    }

    .config-label {
      color: var(--muted);
      font-size: 12px;
    }

    .config-value {
      margin-top: 3px;
      min-height: 29px;
      padding: 6px 7px;
      border: 1px solid #b6bdc6;
      background: #fff;
      color: var(--text);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
    }

    label {
      display: grid;
      gap: 4px;
      color: var(--muted);
      font-size: 12px;
    }

    input,
    select,
    textarea {
      width: 100%;
      min-width: 0;
      padding: 6px 7px;
      border: 1px solid #9aa2ad;
      background: #fff;
      color: var(--text);
      font: inherit;
    }

    button {
      min-height: 32px;
      border: 1px solid #87909b;
      background: linear-gradient(#ffffff, #e4e7eb);
      color: #18202a;
      font: inherit;
      cursor: pointer;
    }

    button.primary {
      border-color: #0068a8;
      background: linear-gradient(#1ea7f3, #008dde);
      color: #fff;
    }

    button.active {
      border-color: #14743a;
      background: linear-gradient(#38c979, #23a455);
      color: #fff;
    }

    button:disabled {
      cursor: not-allowed;
      opacity: 0.58;
    }

    .results {
      display: grid;
      grid-template-columns: 1fr 96px;
      gap: 8px;
      align-content: start;
    }

    .result-label {
      padding: 5px 8px;
      border: 1px solid #b6bdc6;
      background: #f0f2f5;
    }

    .result-value {
      padding: 5px 8px;
      border: 2px inset #d9d9d9;
      background: #fff;
      text-align: right;
      font-variant-numeric: tabular-nums;
    }

    .raw-panel {
      grid-column: 3;
    }

    textarea {
      min-height: 170px;
      resize: vertical;
      font-family: Consolas, "Courier New", monospace;
      font-size: 12px;
    }

    .inline-row {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .inline-row label {
      display: flex;
      align-items: center;
      gap: 6px;
      color: var(--text);
      font-size: 13px;
    }

    .inline-row input[type="checkbox"] {
      width: auto;
    }

    .calibration-panel {
      display: grid;
      grid-template-columns: repeat(3, minmax(140px, auto)) 1fr;
      gap: 8px;
      align-items: center;
      margin-top: 10px;
      padding-top: 10px;
      border-top: 1px solid #c7cdd5;
    }

    .calibration-status {
      min-width: 0;
      color: var(--muted);
      font-size: 12px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .message {
      color: var(--muted);
      font-size: 12px;
      min-height: 16px;
    }

    @media (max-width: 1050px) {
      main {
        grid-template-columns: 1fr;
        grid-template-rows: auto;
      }

      .settings,
      .raw-panel {
        grid-column: auto;
      }

      .form-grid {
        grid-template-columns: repeat(2, minmax(120px, 1fr));
      }

      .config-grid {
        grid-template-columns: repeat(2, minmax(120px, 1fr));
      }

      .sphere-panel,
      .ellipse-panel {
        min-height: 360px;
      }
    }

    @media (max-width: 640px) {
      header {
        align-items: flex-start;
        flex-direction: column;
      }

      .settings {
        grid-template-columns: 1fr;
      }

      .form-grid {
        grid-template-columns: 1fr;
      }

      .config-grid {
        grid-template-columns: 1fr;
      }

      .calibration-panel {
        grid-template-columns: 1fr;
      }

      .gauge-panel {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>
<body>
  <header>
    <h1>IPM5300 inline polarimeter <span class="version-badge">v__APP_VERSION__</span></h1>
    <div class="status"><span id="statusDot" class="dot"></span><span id="statusText">Disconnected</span></div>
  </header>

  <main>
    <fieldset class="sphere-panel">
      <legend>Poincare Sphere</legend>
      <div id="sphereHost" class="sphere-host">
        <div id="threeSphere"></div>
        <div id="sphereOverlay" class="sphere-overlay">drag to rotate</div>
      </div>
    </fieldset>

    <fieldset class="gauge-panel">
      <legend>Optical Power</legend>
      <div class="gauge">
        <div class="gauge-title">P [dBm]</div>
        <div class="bar-wrap">
          <div id="powerFill" class="bar-fill"></div>
          <div id="powerTicks" class="ticks"></div>
        </div>
        <div id="powerValue" class="readout">--</div>
      </div>
      <div class="gauge">
        <div class="gauge-title">DOP [%]</div>
        <div class="bar-wrap">
          <div id="dopFill" class="bar-fill"></div>
          <div id="dopTicks" class="ticks"></div>
        </div>
        <div id="dopValue" class="readout">--</div>
      </div>
    </fieldset>

    <fieldset class="ellipse-panel">
      <legend>Polarisation Ellipse</legend>
      <canvas id="ellipse"></canvas>
    </fieldset>

    <fieldset class="settings">
      <legend>Measurement Settings</legend>
      <div class="button-column">
        <button id="connectBtn" class="primary">Connect</button>
        <button id="readBtn">Read Once</button>
        <button id="loggingBtn">Start Logging</button>
        <button id="clearBtn">Clear Log</button>
        <button id="downloadBtn">Download CSV</button>
        <button id="resetViewBtn">Reset View</button>
      </div>
      <div class="settings-main">
        <section class="settings-panel">
          <div class="settings-panel-title">Current Config</div>
          <div class="config-grid">
            <div class="config-item"><div class="config-label">Connection</div><div id="cfgConnection" class="config-value">--</div></div>
            <div class="config-item"><div class="config-label">Card</div><div id="cfgCard" class="config-value">--</div></div>
            <div class="config-item"><div class="config-label">Wavelength</div><div id="cfgWavelength" class="config-value">--</div></div>
            <div class="config-item"><div class="config-label">Average Time</div><div id="cfgAverage" class="config-value">--</div></div>
            <div class="config-item"><div class="config-label">Poll Interval</div><div id="cfgPoll" class="config-value">--</div></div>
            <div class="config-item"><div class="config-label">Log Limit</div><div id="cfgLogLimit" class="config-value">--</div></div>
            <div class="config-item"><div class="config-label">Runtime</div><div id="cfgRuntime" class="config-value">--</div></div>
            <div class="config-item"><div class="config-label">Calibration</div><div id="cfgCalibration" class="config-value">identity</div></div>
          </div>
        </section>

        <section class="settings-panel">
          <div class="settings-panel-title">Set New Config</div>
          <div class="form-grid">
            <label>Host
              <input id="hostInput" value="192.168.144.128">
            </label>
            <label>Port
              <input id="portInput" type="number" value="2402">
            </label>
            <label>Card
              <input id="cardInput" value="CARDIS-P53 at 192.168.248.1">
            </label>
            <label>Wavelength [nm]
              <input id="wavelengthInput" type="number" step="0.001" value="1550.000">
            </label>
            <label>Average Time
              <select id="averageSelect"></select>
            </label>
            <label>Poll Interval [ms]
              <input id="pollInput" type="number" min="100" step="50" value="300">
            </label>
            <label>Log Points
              <input id="traceMaxInput" type="number" min="10" step="10" value="300">
            </label>
            <label>Advanced Command
              <input id="rawCommandInput" value="4038,">
            </label>
          </div>
          <div class="inline-row" style="margin-top: 10px;">
            <button id="applyBtn">Apply Settings</button>
            <button id="rawCommandBtn">Send Command</button>
            <label><input id="autoPollInput" type="checkbox" checked> Auto Read</label>
            <label><input id="fullInitInput" type="checkbox"> Full Init</label>
            <label><input id="debugInput" type="checkbox"> Server Debug</label>
          </div>
        </section>

        <section class="settings-panel">
          <div class="settings-panel-title">Sphere Calibration</div>
          <div class="calibration-panel">
            <button id="calibrateCurrentBtn">Current -> +S3</button>
            <button id="calibrateLoggedBtn">Logged Mean -> +S3</button>
            <button id="clearCalibrationBtn">Clear Calibration</button>
            <div id="calibrationStatus" class="calibration-status">Calibration: identity</div>
          </div>
        </section>

        <div id="message" class="message"></div>
      </div>
    </fieldset>

    <fieldset class="results">
      <legend>Results</legend>
      <div class="result-label">timestamp</div><div id="timestampResult" class="result-value">--</div>
      <div class="result-label">s1</div><div id="s1Result" class="result-value">--</div>
      <div class="result-label">s2</div><div id="s2Result" class="result-value">--</div>
      <div class="result-label">s3</div><div id="s3Result" class="result-value">--</div>
      <div class="result-label">Az [deg]</div><div id="azResult" class="result-value">--</div>
      <div class="result-label">El [deg]</div><div id="elResult" class="result-value">--</div>
    </fieldset>

    <fieldset class="raw-panel">
      <legend>Raw Data</legend>
      <textarea id="rawLog" readonly></textarea>
    </fieldset>
  </main>

  <script>
    const state = {
      connected: false,
      measurement: null,
      logging: false,
      loggedPoints: [],
      currentConfig: {
        host: "--",
        port: "--",
        card: "--",
        wavelength_nm: null,
        average_time_ms: null,
        poll_interval_ms: 300,
        log_limit: 300,
        auto_read: true,
        full_init: false,
        debug: false
      },
      three: {
        enabled: false,
        loading: false,
        error: null,
        THREE: null,
        renderer: null,
        scene: null,
        camera: null,
        controls: null,
        objects: {}
      },
      calibration: {
        enabled: false,
        matrix: [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        label: "identity",
        source: null,
        createdAt: null
      },
      pollTimer: null,
      busy: false
    };

    const $ = (id) => document.getElementById(id);
    const CALIBRATION_STORAGE_KEY = "thorlabs_ipm_sphere_calibration_v1";
    const THREE_VERSION = "0.160.0";
    const THREE_MODULE_URL = `https://unpkg.com/three@${THREE_VERSION}/build/three.module.js`;
    const ORBIT_CONTROLS_URL = `https://unpkg.com/three@${THREE_VERSION}/examples/jsm/controls/OrbitControls.js`;

    function setMessage(text, kind) {
      const el = $("message");
      el.textContent = text || "";
      el.style.color = kind === "error" ? "var(--bad)" : kind === "warn" ? "var(--warn)" : "var(--muted)";
    }

    async function api(path, body) {
      const options = body === undefined ? {} : {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body)
      };
      const response = await fetch(path, options);
      const data = await response.json();
      if (!response.ok || data.ok === false) {
        throw new Error(data.error || `HTTP ${response.status}`);
      }
      return data;
    }

    function currentSettings() {
      return {
        host: $("hostInput").value.trim(),
        port: Number($("portInput").value),
        card: $("cardInput").value.trim(),
        wavelength_nm: Number($("wavelengthInput").value),
        average_time_ms: Number($("averageSelect").value),
        full_init: $("fullInitInput").checked,
        debug: $("debugInput").checked
      };
    }

    function formatConfigNumber(value, suffix, digits) {
      if (!Number.isFinite(value)) return "--";
      const text = digits > 0
        ? value.toFixed(digits).replace(/(\.\d*?)0+$/, "$1").replace(/\.$/, "")
        : value.toFixed(0);
      return `${text} ${suffix}`;
    }

    function optionMsFromResponse(data, fallback) {
      if (data && data.average_time_option && Number.isFinite(data.average_time_option.ms)) {
        return data.average_time_option.ms;
      }
      return fallback;
    }

    function syncLocalRuntimeConfig() {
      state.currentConfig.poll_interval_ms = Number($("pollInput").value) || 300;
      state.currentConfig.log_limit = Number($("traceMaxInput").value) || 300;
      state.currentConfig.auto_read = $("autoPollInput").checked;
    }

    function setCurrentConfig(config) {
      state.currentConfig = {...state.currentConfig, ...config};
      syncLocalRuntimeConfig();
      updateCurrentConfigPanel();
    }

    function updateCurrentConfigPanel() {
      const cfg = state.currentConfig;
      const connectedLabel = state.connected ? "connected" : "not connected";
      $("cfgConnection").textContent = cfg.host === "--" ? "--" : `${cfg.host}:${cfg.port} (${connectedLabel})`;
      $("cfgCard").textContent = cfg.card || "--";
      $("cfgWavelength").textContent = formatConfigNumber(cfg.wavelength_nm, "nm", 3);
      $("cfgAverage").textContent = formatConfigNumber(cfg.average_time_ms, "ms", 3);
      $("cfgPoll").textContent = formatConfigNumber(cfg.poll_interval_ms, "ms", 0);
      $("cfgLogLimit").textContent = Number.isFinite(cfg.log_limit) ? `${cfg.log_limit} points` : "--";
      $("cfgRuntime").textContent = [
        cfg.auto_read ? "auto" : "manual",
        state.logging ? "logging" : "not logging",
        cfg.full_init ? "full init" : "quick init",
        cfg.debug ? "debug" : "no debug"
      ].join(" / ");
      $("cfgCalibration").textContent = state.calibration.enabled ? state.calibration.label : "identity";
    }

    function setConnected(connected, detail) {
      state.connected = connected;
      $("statusDot").classList.toggle("connected", connected);
      $("statusText").textContent = connected ? `Connected${detail ? " - " + detail : ""}` : "Disconnected";
      $("connectBtn").textContent = connected ? "Reconnect" : "Connect";
      updateCurrentConfigPanel();
    }

    function clamp(value, min, max) {
      return Math.max(min, Math.min(max, value));
    }

    function formatNumber(value, digits) {
      return Number.isFinite(value) ? value.toFixed(digits) : "--";
    }

    function identityMatrix() {
      return [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
    }

    function normalizeVector(v) {
      const length = Math.hypot(v.x, v.y, v.z);
      if (!Number.isFinite(length) || length < 1e-12) {
        return null;
      }
      return {x: v.x / length, y: v.y / length, z: v.z / length};
    }

    function dot(a, b) {
      return a.x * b.x + a.y * b.y + a.z * b.z;
    }

    function cross(a, b) {
      return {
        x: a.y * b.z - a.z * b.y,
        y: a.z * b.x - a.x * b.z,
        z: a.x * b.y - a.y * b.x
      };
    }

    function matrixFromAxisAngle(axis, angle) {
      const u = normalizeVector(axis);
      if (!u) return identityMatrix();
      const c = Math.cos(angle);
      const s = Math.sin(angle);
      const t = 1 - c;
      return [
        [t * u.x * u.x + c, t * u.x * u.y - s * u.z, t * u.x * u.z + s * u.y],
        [t * u.x * u.y + s * u.z, t * u.y * u.y + c, t * u.y * u.z - s * u.x],
        [t * u.x * u.z - s * u.y, t * u.y * u.z + s * u.x, t * u.z * u.z + c]
      ];
    }

    function rotationMatrixBetween(from, to) {
      const a = normalizeVector(from);
      const b = normalizeVector(to);
      if (!a || !b) return null;

      const c = clamp(dot(a, b), -1, 1);
      if (c > 0.999999) return identityMatrix();

      if (c < -0.999999) {
        const fallback = Math.abs(a.x) < 0.8 ? {x: 1, y: 0, z: 0} : {x: 0, y: 1, z: 0};
        return matrixFromAxisAngle(cross(a, fallback), Math.PI);
      }

      const v = cross(a, b);
      const s = Math.hypot(v.x, v.y, v.z);
      const k = (1 - c) / (s * s);
      const vx = [
        [0, -v.z, v.y],
        [v.z, 0, -v.x],
        [-v.y, v.x, 0]
      ];
      const vx2 = [
        [
          vx[0][0] * vx[0][0] + vx[0][1] * vx[1][0] + vx[0][2] * vx[2][0],
          vx[0][0] * vx[0][1] + vx[0][1] * vx[1][1] + vx[0][2] * vx[2][1],
          vx[0][0] * vx[0][2] + vx[0][1] * vx[1][2] + vx[0][2] * vx[2][2]
        ],
        [
          vx[1][0] * vx[0][0] + vx[1][1] * vx[1][0] + vx[1][2] * vx[2][0],
          vx[1][0] * vx[0][1] + vx[1][1] * vx[1][1] + vx[1][2] * vx[2][1],
          vx[1][0] * vx[0][2] + vx[1][1] * vx[1][2] + vx[1][2] * vx[2][2]
        ],
        [
          vx[2][0] * vx[0][0] + vx[2][1] * vx[1][0] + vx[2][2] * vx[2][0],
          vx[2][0] * vx[0][1] + vx[2][1] * vx[1][1] + vx[2][2] * vx[2][1],
          vx[2][0] * vx[0][2] + vx[2][1] * vx[1][2] + vx[2][2] * vx[2][2]
        ]
      ];
      return identityMatrix().map((row, r) => row.map((value, col) => value + vx[r][col] + vx2[r][col] * k));
    }

    function multiplyMatrixVector(matrix, v) {
      return {
        x: matrix[0][0] * v.x + matrix[0][1] * v.y + matrix[0][2] * v.z,
        y: matrix[1][0] * v.x + matrix[1][1] * v.y + matrix[1][2] * v.z,
        z: matrix[2][0] * v.x + matrix[2][1] * v.y + matrix[2][2] * v.z
      };
    }

    function isValidMatrix(matrix) {
      return Array.isArray(matrix)
        && matrix.length === 3
        && matrix.every((row) => Array.isArray(row) && row.length === 3 && row.every(Number.isFinite));
    }

    function setupTicks(containerId, values, min, max) {
      const container = $(containerId);
      container.innerHTML = "";
      values.forEach((value) => {
        const tick = document.createElement("div");
        tick.className = "tick";
        tick.style.bottom = `${((value - min) / (max - min)) * 100}%`;
        tick.textContent = value;
        container.appendChild(tick);
      });
    }

    function updateGauges(measurement) {
      const powerMin = -50;
      const powerMax = 15;
      const dopMin = 0;
      const dopMax = 110;
      $("powerValue").textContent = formatNumber(measurement.power_dbm, 2);
      $("dopValue").textContent = formatNumber(measurement.dop_percent, 2);
      $("powerFill").style.height = `${clamp((measurement.power_dbm - powerMin) / (powerMax - powerMin), 0, 1) * 100}%`;
      $("dopFill").style.height = `${clamp((measurement.dop_percent - dopMin) / (dopMax - dopMin), 0, 1) * 100}%`;
    }

    function sizeCanvas(canvas) {
      const ratio = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = Math.max(1, Math.floor(rect.width * ratio));
      canvas.height = Math.max(1, Math.floor(rect.height * ratio));
      const ctx = canvas.getContext("2d");
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      return {ctx, width: rect.width, height: rect.height};
    }

    function rawSphereVector(measurement) {
      let x = measurement.s1;
      let y = measurement.s2;
      let z = measurement.s3;
      const length = Math.hypot(x, y, z);
      if (length > 1) {
        x /= length;
        y /= length;
        z /= length;
      }
      return {x, y, z};
    }

    function calibratedSphereVector(measurement) {
      const raw = rawSphereVector(measurement);
      if (!state.calibration.enabled) return raw;
      return multiplyMatrixVector(state.calibration.matrix, raw);
    }

    function sphereVector(measurement) {
      return calibratedSphereVector(measurement);
    }

    function updateCalibrationStatus() {
      const status = $("calibrationStatus");
      if (!status) return;
      if (!state.calibration.enabled) {
        status.textContent = "Calibration: identity";
        status.title = "";
        $("cfgCalibration").textContent = "identity";
        return;
      }
      const text = `Calibration: ${state.calibration.label}`;
      status.textContent = text;
      status.title = `${text}${state.calibration.createdAt ? " saved " + state.calibration.createdAt : ""}`;
      $("cfgCalibration").textContent = state.calibration.label;
    }

    function saveCalibration() {
      try {
        localStorage.setItem(CALIBRATION_STORAGE_KEY, JSON.stringify(state.calibration));
      } catch (error) {
        setMessage(`Calibration could not be saved: ${error.message}`, "warn");
      }
    }

    function loadCalibration() {
      try {
        const raw = localStorage.getItem(CALIBRATION_STORAGE_KEY);
        if (!raw) return;
        const calibration = JSON.parse(raw);
        if (calibration && isValidMatrix(calibration.matrix)) {
          state.calibration = {
            enabled: Boolean(calibration.enabled),
            matrix: calibration.matrix,
            label: calibration.label || "saved calibration",
            source: calibration.source || null,
            createdAt: calibration.createdAt || null
          };
        }
      } catch (error) {
        setMessage(`Saved calibration ignored: ${error.message}`, "warn");
      }
    }

    function setCalibrationFromVector(vector, label, source) {
      const normalized = normalizeVector(vector);
      if (!normalized) {
        setMessage("Calibration failed: reference vector is too small", "error");
        return;
      }

      const matrix = rotationMatrixBetween(normalized, {x: 0, y: 0, z: 1});
      if (!matrix) {
        setMessage("Calibration failed: could not build rotation matrix", "error");
        return;
      }

      state.calibration = {
        enabled: true,
        matrix,
        label,
        source,
        createdAt: new Date().toISOString()
      };
      saveCalibration();
      updateCalibrationStatus();
      setMessage(`${label} saved to local storage`);
      redraw();
    }

    function calibrateCurrentToS3() {
      if (!state.measurement) {
        setMessage("Read one measurement before calibrating current point", "warn");
        return;
      }
      const raw = rawSphereVector(state.measurement);
      setCalibrationFromVector(raw, "current -> +S3", {
        type: "current",
        raw,
        timestamp: state.measurement.timestamp
      });
    }

    function calibrateLoggedMeanToS3() {
      if (state.loggedPoints.length === 0) {
        setMessage("Start logging and collect points before calibrating from logged mean", "warn");
        return;
      }
      const sum = state.loggedPoints.reduce((acc, measurement) => {
        const v = normalizeVector(rawSphereVector(measurement));
        if (!v) return acc;
        acc.x += v.x;
        acc.y += v.y;
        acc.z += v.z;
        acc.count += 1;
        return acc;
      }, {x: 0, y: 0, z: 0, count: 0});

      if (sum.count === 0) {
        setMessage("Calibration failed: logged points have no usable Stokes vectors", "error");
        return;
      }

      const mean = {x: sum.x / sum.count, y: sum.y / sum.count, z: sum.z / sum.count};
      setCalibrationFromVector(mean, `logged mean (${sum.count}) -> +S3`, {
        type: "logged_mean",
        count: sum.count,
        raw: mean
      });
    }

    function clearCalibration() {
      state.calibration = {
        enabled: false,
        matrix: identityMatrix(),
        label: "identity",
        source: null,
        createdAt: null
      };
      try {
        localStorage.removeItem(CALIBRATION_STORAGE_KEY);
      } catch (_error) {
      }
      updateCalibrationStatus();
      setMessage("Sphere calibration cleared");
      redraw();
    }

    function updateSphereOverlay() {
      const overlay = $("sphereOverlay");
      if (!overlay) return;
      const mode = state.three.enabled ? "Three.js" : state.three.loading ? "Three.js loading" : "Three.js unavailable";
      const cal = state.calibration.enabled ? "calibrated" : "raw";
      const log = state.logging ? `logging ${state.loggedPoints.length}` : `log ${state.loggedPoints.length}`;
      const point = state.measurement ? sphereVector(state.measurement) : null;
      overlay.innerHTML = point
        ? `${mode} - ${cal}<br>${log}<br>s=(${point.x.toFixed(3)}, ${point.y.toFixed(3)}, ${point.z.toFixed(3)})`
        : `${mode} - ${cal}<br>${log}`;
    }

    function makeThreeTextSprite(text, color) {
      const THREE = state.three.THREE;
      const canvas = document.createElement("canvas");
      canvas.width = 160;
      canvas.height = 64;
      const ctx = canvas.getContext("2d");
      ctx.font = "bold 28px Consolas, monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = color;
      ctx.fillText(text, canvas.width / 2, canvas.height / 2);
      const texture = new THREE.CanvasTexture(canvas);
      const material = new THREE.SpriteMaterial({map: texture, transparent: true});
      const sprite = new THREE.Sprite(material);
      sprite.scale.set(0.34, 0.14, 1);
      return sprite;
    }

    function addThreeLine(group, points, color, opacity, dashed) {
      const THREE = state.three.THREE;
      const geometry = new THREE.BufferGeometry().setFromPoints(
        points.map((p) => new THREE.Vector3(p.x, p.y, p.z))
      );
      const materialOptions = {
        color,
        transparent: opacity < 1,
        opacity,
        depthWrite: false
      };
      const material = dashed
        ? new THREE.LineDashedMaterial({...materialOptions, dashSize: 0.025, gapSize: 0.025})
        : new THREE.LineBasicMaterial(materialOptions);
      const line = new THREE.Line(geometry, material);
      if (dashed) line.computeLineDistances();
      group.add(line);
      return line;
    }

    function addThreeGrid(group) {
      const seg = 128;
      [-60, -30, 0, 30, 60].forEach((lat) => {
        const a = lat * Math.PI / 180;
        const z = Math.sin(a);
        const c = Math.cos(a);
        const points = [];
        for (let k = 0; k <= seg; k++) {
          const u = 2 * Math.PI * k / seg;
          points.push({x: Math.cos(u) * c, y: Math.sin(u) * c, z});
        }
        addThreeLine(group, points, 0x9aa2ad, 0.48, true);
      });

      for (let m = 0; m < 6; m++) {
        const u0 = Math.PI * m / 6;
        const cu = Math.cos(u0);
        const su = Math.sin(u0);
        const points = [];
        for (let k = 0; k <= seg; k++) {
          const v = 2 * Math.PI * k / seg;
          points.push({x: cu * Math.sin(v), y: su * Math.sin(v), z: Math.cos(v)});
        }
        addThreeLine(group, points, 0x9aa2ad, 0.48, true);
      }
    }

    function addThreeAxis(group, vector, label, color) {
      const THREE = state.three.THREE;
      addThreeLine(group, [
        {x: -vector.x, y: -vector.y, z: -vector.z},
        {x: vector.x, y: vector.y, z: vector.z}
      ], color, 1, false);
      const sprite = makeThreeTextSprite(label, `#${color.toString(16).padStart(6, "0")}`);
      sprite.position.set(vector.x * 1.14, vector.y * 1.14, vector.z * 1.14);
      group.add(sprite);

      const tipGeometry = new THREE.SphereGeometry(0.026, 16, 8);
      const tipMaterial = new THREE.MeshBasicMaterial({color});
      const tip = new THREE.Mesh(tipGeometry, tipMaterial);
      tip.position.set(vector.x, vector.y, vector.z);
      group.add(tip);
    }

    function disposeThreeObject(object) {
      if (!object) return;
      object.traverse((child) => {
        if (child.geometry) child.geometry.dispose();
        if (child.material) {
          const materials = Array.isArray(child.material) ? child.material : [child.material];
          materials.forEach((material) => {
            if (material.map) material.map.dispose();
            material.dispose();
          });
        }
      });
    }

    function syncThreeSphereSize() {
      if (!state.three.enabled) return;
      const container = $("threeSphere");
      const {renderer, camera} = state.three;
      const width = Math.max(1, container.clientWidth);
      const height = Math.max(1, container.clientHeight);
      const size = renderer.getSize(new state.three.THREE.Vector2());
      if (size.x !== width || size.y !== height) {
        renderer.setSize(width, height, false);
        camera.aspect = width / height;
        camera.updateProjectionMatrix();
      }
    }

    function rebuildThreeLoggedPoints() {
      if (!state.three.enabled) return;
      const THREE = state.three.THREE;
      const scene = state.three.scene;
      const previous = state.three.objects.loggedPoints;
      if (previous) {
        scene.remove(previous);
        disposeThreeObject(previous);
      }

      const positions = [];
      const colors = [];
      state.loggedPoints.forEach((measurement, index) => {
        const point = sphereVector(measurement);
        const age = (index + 1) / Math.max(1, state.loggedPoints.length);
        const color = new THREE.Color().setHSL(0.57, 0.88, 0.36 + 0.28 * age);
        positions.push(point.x, point.y, point.z);
        colors.push(color.r, color.g, color.b);
      });

      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
      geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
      const material = new THREE.PointsMaterial({
        size: 0.035,
        vertexColors: true,
        transparent: true,
        opacity: 0.86,
        depthWrite: false
      });
      const points = new THREE.Points(geometry, material);
      state.three.objects.loggedPoints = points;
      scene.add(points);
    }

    function updateThreeSphere() {
      if (!state.three.enabled) {
        updateSphereOverlay();
        return;
      }
      const THREE = state.three.THREE;
      syncThreeSphereSize();
      rebuildThreeLoggedPoints();

      const current = state.three.objects.currentPoint;
      if (state.measurement) {
        const point = sphereVector(state.measurement);
        current.visible = true;
        current.position.set(point.x, point.y, point.z);
        current.material.color.set(state.logging ? 0x23a455 : 0x004cff);
      } else {
        current.visible = false;
      }
      updateSphereOverlay();
      state.three.renderer.render(state.three.scene, state.three.camera);
    }

    async function initThreeSphere() {
      if (state.three.enabled || state.three.loading) return;
      state.three.loading = true;
      updateSphereOverlay();
      try {
        const THREE = await import(THREE_MODULE_URL);
        const {OrbitControls} = await import(ORBIT_CONTROLS_URL);
        state.three.THREE = THREE;

        const container = $("threeSphere");
        const renderer = new THREE.WebGLRenderer({antialias: true});
        renderer.setPixelRatio(window.devicePixelRatio || 1);
        renderer.setClearColor(0xffffff, 1);
        container.appendChild(renderer.domElement);

        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(42, 1, 0.01, 100);
        camera.up.set(0, 0, 1);
        camera.position.set(2.5, -3.0, 2.0);

        const controls = new OrbitControls(camera, renderer.domElement);
        controls.target.set(0, 0, 0);
        controls.enableDamping = true;
        controls.dampingFactor = 0.08;
        controls.minDistance = 1.65;
        controls.maxDistance = 6;

        const root = new THREE.Group();
        scene.add(root);
        addThreeGrid(root);
        addThreeLine(root, Array.from({length: 129}, (_v, k) => {
          const u = 2 * Math.PI * k / 128;
          return {x: Math.cos(u), y: Math.sin(u), z: 0};
        }), 0x20242a, 0.70, false);
        addThreeAxis(root, {x: 1, y: 0, z: 0}, "S1", 0x2563eb);
        addThreeAxis(root, {x: 0, y: 1, z: 0}, "S2", 0xdc2626);
        addThreeAxis(root, {x: 0, y: 0, z: 1}, "S3", 0x16a34a);

        const currentPoint = new THREE.Mesh(
          new THREE.SphereGeometry(0.055, 24, 12),
          new THREE.MeshBasicMaterial({color: 0x004cff})
        );
        currentPoint.visible = false;
        scene.add(currentPoint);

        state.three.renderer = renderer;
        state.three.scene = scene;
        state.three.camera = camera;
        state.three.controls = controls;
        state.three.objects.root = root;
        state.three.objects.currentPoint = currentPoint;
        state.three.enabled = true;
        state.three.loading = false;
        $("threeSphere").classList.add("active");

        const animate = () => {
          if (!state.three.enabled) return;
          requestAnimationFrame(animate);
          syncThreeSphereSize();
          controls.update();
          renderer.render(scene, camera);
        };
        animate();
        updateThreeSphere();
      } catch (error) {
        state.three.loading = false;
        state.three.error = error.message;
        const container = $("threeSphere");
        container.classList.add("active");
        container.innerHTML = `<div class="sphere-error">Three.js could not be loaded.<br>${error.message}</div>`;
        updateSphereOverlay();
        setMessage(`Three.js unavailable: ${error.message}`, "error");
      }
    }

    function drawSphere() {
      updateThreeSphere();
    }

    function drawEllipse() {
      const canvas = $("ellipse");
      const {ctx, width, height} = sizeCanvas(canvas);
      ctx.clearRect(0, 0, width, height);
      const cx = width / 2;
      const cy = height / 2;
      const r = Math.max(40, Math.min(width, height) * 0.39);

      ctx.strokeStyle = "#222";
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.stroke();

      ctx.setLineDash([4, 4]);
      ctx.beginPath();
      ctx.moveTo(cx - r, cy);
      ctx.lineTo(cx + r, cy);
      ctx.moveTo(cx, cy - r);
      ctx.lineTo(cx, cy + r);
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.fillStyle = "#32363c";
      ctx.font = "15px Consolas, monospace";
      ctx.fillText("RIGHT", width - 82, 26);

      const m = state.measurement;
      if (m) {
        const angle = (m.azimuth_deg * Math.PI) / 180;
        const minor = Math.max(8, r * (0.12 + clamp(Math.abs(m.ellipticity_deg) / 45, 0, 1) * 0.30));
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(angle);
        ctx.strokeStyle = "#333";
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.ellipse(0, 0, r * 0.92, minor, 0, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();

        ctx.fillStyle = "rgba(230, 238, 247, 0.88)";
        ctx.fillRect(width - 116, height - 57, 109, 48);
        ctx.fillStyle = "#233142";
        ctx.font = "14px Consolas, monospace";
        ctx.fillText(`Az ${m.azimuth_deg.toFixed(2)}`, width - 106, height - 35);
        ctx.fillText(`El ${m.ellipticity_deg.toFixed(2)}`, width - 106, height - 16);
      }
    }

    function redraw() {
      drawSphere();
      drawEllipse();
    }

    function updateMeasurement(measurement) {
      state.measurement = measurement;
      if (state.logging) {
        const maxTrace = Math.max(10, Number($("traceMaxInput").value) || 300);
        state.loggedPoints.push(measurement);
        while (state.loggedPoints.length > maxTrace) state.loggedPoints.shift();
      }

      $("timestampResult").textContent = measurement.timestamp || "--";
      $("s1Result").textContent = formatNumber(measurement.s1, 3);
      $("s2Result").textContent = formatNumber(measurement.s2, 3);
      $("s3Result").textContent = formatNumber(measurement.s3, 3);
      $("azResult").textContent = formatNumber(measurement.azimuth_deg, 2);
      $("elResult").textContent = formatNumber(measurement.ellipticity_deg, 2);
      updateGauges(measurement);

      const rawLog = $("rawLog");
      rawLog.value += `${measurement.timestamp}  ${measurement.raw}\n`;
      rawLog.scrollTop = rawLog.scrollHeight;
      redraw();
    }

    async function readOnce() {
      if (state.busy) return;
      state.busy = true;
      try {
        const data = await api("/api/measure");
        setConnected(true, data.host ? `${data.host}:${data.port}` : "");
        updateMeasurement(data.measurement);
        setMessage(state.logging ? `Logging: ${state.loggedPoints.length} points` : "Measurement updated");
      } catch (error) {
        setConnected(false);
        setMessage(error.message, "error");
      } finally {
        state.busy = false;
      }
    }

    function startPolling() {
      stopPolling();
      if (!$("autoPollInput").checked) return;
      const interval = Math.max(100, Number($("pollInput").value) || 300);
      state.pollTimer = window.setInterval(readOnce, interval);
    }

    function stopPolling() {
      if (state.pollTimer) {
        window.clearInterval(state.pollTimer);
        state.pollTimer = null;
      }
    }

    function handleRuntimeConfigChange() {
      syncLocalRuntimeConfig();
      updateCurrentConfigPanel();
    }

    async function connect() {
      stopPolling();
      setMessage("Connecting...");
      try {
        const settings = currentSettings();
        const data = await api("/api/connect", settings);
        setConnected(true, `${data.host}:${data.port}`);
        setCurrentConfig({
          host: data.host || settings.host,
          port: data.port || settings.port,
          card: data.card || settings.card,
          wavelength_nm: Number.isFinite(data.wavelength_nm) ? data.wavelength_nm : settings.wavelength_nm,
          average_time_ms: optionMsFromResponse(data, settings.average_time_ms),
          full_init: data.full_init ?? settings.full_init,
          debug: data.debug ?? settings.debug
        });
        setMessage("Connected and initialized");
        await readOnce();
        startPolling();
      } catch (error) {
        setConnected(false);
        setMessage(error.message, "error");
      }
    }

    async function applySettings() {
      setMessage("Applying settings...");
      try {
        const settings = currentSettings();
        const data = await api("/api/settings", settings);
        const option = data.average_time_option;
        $("averageSelect").value = String(option.ms);
        setCurrentConfig({
          host: data.host || settings.host,
          port: data.port || settings.port,
          card: data.card || settings.card,
          wavelength_nm: Number.isFinite(data.wavelength_nm) ? data.wavelength_nm : settings.wavelength_nm,
          average_time_ms: optionMsFromResponse(data, settings.average_time_ms),
          full_init: data.full_init ?? settings.full_init,
          debug: data.debug ?? settings.debug
        });
        setMessage(`Applied: wavelength ${data.wavelength_nm} nm, average ${option.ms} ms`);
        await readOnce();
      } catch (error) {
        setMessage(error.message, "error");
      }
    }

    async function sendRawCommand() {
      const command = $("rawCommandInput").value.trim();
      if (!command) return;
      try {
        const data = await api("/api/raw", {command});
        $("rawLog").value += `RAW COMMAND ${command}\n${data.response}\n`;
        setMessage("Raw command sent");
      } catch (error) {
        setMessage(error.message, "error");
      }
    }

    function toggleLogging() {
      state.logging = !state.logging;
      const button = $("loggingBtn");
      button.textContent = state.logging ? "Stop Logging" : "Start Logging";
      button.classList.toggle("active", state.logging);
      if (state.logging && $("autoPollInput").checked && !state.pollTimer) {
        startPolling();
      }
      updateCurrentConfigPanel();
      setMessage(state.logging ? `Logging started: ${state.loggedPoints.length} existing points` : `Logging stopped: ${state.loggedPoints.length} points`);
      redraw();
    }

    function clearTrace() {
      state.loggedPoints = [];
      $("rawLog").value = "";
      setMessage("Log cleared");
      redraw();
    }

    function downloadCsv() {
      const rows = [
        [
          "timestamp",
          "power_dbm",
          "s1",
          "s2",
          "s3",
          "cal_s1",
          "cal_s2",
          "cal_s3",
          "dop_percent",
          "azimuth_deg",
          "ellipticity_deg",
          "calibration",
          "raw"
        ],
        ...state.loggedPoints.map((m) => {
          const cal = calibratedSphereVector(m);
          return [
            m.timestamp,
            m.power_dbm,
            m.s1,
            m.s2,
            m.s3,
            cal.x,
            cal.y,
            cal.z,
            m.dop_percent,
            m.azimuth_deg,
            m.ellipticity_deg,
            state.calibration.enabled ? state.calibration.label : "identity",
            m.raw
          ];
        })
      ];
      const csv = rows.map((row) => row.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(",")).join("\n");
      const blob = new Blob([csv], {type: "text/csv"});
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "ipm_measurements.csv";
      link.click();
      URL.revokeObjectURL(url);
    }

    function resetSphereView() {
      if (state.three.enabled) {
        state.three.camera.position.set(2.5, -3.0, 2.0);
        state.three.camera.up.set(0, 0, 1);
        state.three.controls.target.set(0, 0, 0);
        state.three.controls.update();
      }
      redraw();
    }

    async function loadOptions() {
      const data = await api("/api/options");
      $("hostInput").value = data.defaults.host;
      $("portInput").value = data.defaults.port;
      $("cardInput").value = data.defaults.card;
      $("wavelengthInput").value = data.defaults.wavelength_nm.toFixed(3);
      const select = $("averageSelect");
      select.innerHTML = "";
      data.average_time_options.forEach((option) => {
        const item = document.createElement("option");
        item.value = String(option.ms);
        item.textContent = `${option.ms} ms`;
        if (option.ms === data.defaults.average_time_ms) item.selected = true;
        select.appendChild(item);
      });
      setupTicks("powerTicks", [15, 0, -10, -20, -30, -40, -50], -50, 15);
      setupTicks("dopTicks", [110, 100, 90, 80, 70, 60, 50, 40, 30, 20, 10, 0], 0, 110);
      loadCalibration();
      updateCalibrationStatus();
      setCurrentConfig({
        host: data.defaults.host,
        port: data.defaults.port,
        card: data.defaults.card,
        wavelength_nm: data.defaults.wavelength_nm,
        average_time_ms: data.defaults.average_time_ms
      });
      redraw();
    }

    $("connectBtn").addEventListener("click", connect);
    $("readBtn").addEventListener("click", readOnce);
    $("loggingBtn").addEventListener("click", toggleLogging);
    $("applyBtn").addEventListener("click", applySettings);
    $("rawCommandBtn").addEventListener("click", sendRawCommand);
    $("clearBtn").addEventListener("click", clearTrace);
    $("downloadBtn").addEventListener("click", downloadCsv);
    $("resetViewBtn").addEventListener("click", resetSphereView);
    $("calibrateCurrentBtn").addEventListener("click", calibrateCurrentToS3);
    $("calibrateLoggedBtn").addEventListener("click", calibrateLoggedMeanToS3);
    $("clearCalibrationBtn").addEventListener("click", clearCalibration);
    $("autoPollInput").addEventListener("change", () => { handleRuntimeConfigChange(); startPolling(); });
    $("pollInput").addEventListener("change", () => { handleRuntimeConfigChange(); startPolling(); });
    $("traceMaxInput").addEventListener("change", handleRuntimeConfigChange);
    $("fullInitInput").addEventListener("change", handleRuntimeConfigChange);
    $("debugInput").addEventListener("change", handleRuntimeConfigChange);
    window.addEventListener("resize", redraw);

    initThreeSphere();
    loadOptions().catch((error) => setMessage(error.message, "error"));
  </script>
</body>
</html>
"""


class InstrumentController:
    def __init__(self):
        self.lock = threading.RLock()
        self.client = None
        self.host = DEFAULT_HOST
        self.port = DEFAULT_PORT
        self.card = DEFAULT_CARD
        self.wavelength_nm = DEFAULT_WAVELENGTH_NM
        self.average_time_ms = DEFAULT_AVERAGE_TIME_MS
        self.full_init = False
        self.debug = False

    def is_connected(self):
        return self.client is not None

    def connect(self, settings):
        with self.lock:
            self.disconnect()
            self.host = settings.get("host") or self.host
            self.port = int(settings.get("port") or self.port)
            self.card = settings.get("card") or self.card
            self.wavelength_nm = float(settings.get("wavelength_nm", self.wavelength_nm))
            self.average_time_ms = float(settings.get("average_time_ms", self.average_time_ms))
            self.full_init = bool(settings.get("full_init", self.full_init))
            self.debug = bool(settings.get("debug", self.debug))

            self.client = IpmClient.connect(self.host, self.port, debug=self.debug)
            self.client.open_card(self.card)
            self.client.initialize(
                wavelength_nm=self.wavelength_nm,
                average_time_ms=self.average_time_ms,
                full_init=self.full_init,
            )
            return self.status()

    def disconnect(self):
        with self.lock:
            if self.client is not None:
                try:
                    self.client.close()
                finally:
                    self.client = None

    def ensure_connected(self):
        if self.client is None:
            self.client = IpmClient.connect(self.host, self.port, debug=self.debug)
            self.client.open_card(self.card)
            self.client.initialize(
                wavelength_nm=self.wavelength_nm,
                average_time_ms=self.average_time_ms,
                full_init=self.full_init,
            )

    def apply_settings(self, settings):
        with self.lock:
            next_host = settings.get("host") or self.host
            next_port = int(settings.get("port") or self.port)
            next_card = settings.get("card") or self.card
            needs_reconnect = (
                self.client is not None
                and (next_host != self.host or next_port != self.port or next_card != self.card)
            )

            self.host = next_host
            self.port = next_port
            self.card = next_card
            self.wavelength_nm = float(settings.get("wavelength_nm", self.wavelength_nm))
            self.average_time_ms = float(settings.get("average_time_ms", self.average_time_ms))
            self.full_init = bool(settings.get("full_init", self.full_init))
            self.debug = bool(settings.get("debug", self.debug))

            if needs_reconnect:
                self.disconnect()

            self.ensure_connected()
            responses = self.client.apply_settings(
                wavelength_nm=self.wavelength_nm,
                average_time_ms=self.average_time_ms,
            )
            option = closest_average_time_option(self.average_time_ms)
            self.average_time_ms = option["ms"]
            return {
                "ok": True,
                "connected": self.is_connected(),
                "host": self.host,
                "port": self.port,
                "card": self.card,
                "wavelength_nm": self.wavelength_nm,
                "average_time_option": option,
                "full_init": self.full_init,
                "debug": self.debug,
                "responses": responses,
            }

    def measure(self):
        with self.lock:
            self.ensure_connected()
            measurement = self.client.query_measurement()
            return {
                "ok": True,
                "host": self.host,
                "port": self.port,
                "measurement": measurement,
            }

    def send_raw(self, command):
        with self.lock:
            self.ensure_connected()
            return {
                "ok": True,
                "command": command,
                "response": self.client.send(command),
            }

    def status(self):
        option = closest_average_time_option(self.average_time_ms)
        return {
            "ok": True,
            "connected": self.is_connected(),
            "host": self.host,
            "port": self.port,
            "card": self.card,
            "wavelength_nm": self.wavelength_nm,
            "average_time_option": option,
            "full_init": self.full_init,
            "debug": self.debug,
        }


controller = InstrumentController()


def render_index_html():
    return INDEX_HTML.replace("__APP_VERSION__", APP_VERSION)


class IpmRequestHandler(BaseHTTPRequestHandler):
    server_version = "ThorlabsIpmHTTP/0.1"

    def do_GET(self):
        path = urlparse(self.path).path
        try:
            if path == "/":
                body = render_index_html().encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_no_cache_headers()
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif path == "/api/options":
                self.send_json({
                    "ok": True,
                    "app_version": APP_VERSION,
                    "defaults": {
                        "host": DEFAULT_HOST,
                        "port": DEFAULT_PORT,
                        "card": DEFAULT_CARD,
                        "wavelength_nm": DEFAULT_WAVELENGTH_NM,
                        "average_time_ms": DEFAULT_AVERAGE_TIME_MS,
                    },
                    "average_time_options": AVERAGE_TIME_OPTIONS,
                })
            elif path == "/api/status":
                self.send_json(controller.status())
            elif path == "/api/measure":
                self.send_json(controller.measure())
            else:
                self.send_error(404)
        except Exception as exc:
            self.send_json({"ok": False, "error": str(exc)}, status=500)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            payload = self.read_json()
            if path == "/api/connect":
                self.send_json(controller.connect(payload))
            elif path == "/api/disconnect":
                controller.disconnect()
                self.send_json({"ok": True})
            elif path == "/api/settings":
                self.send_json(controller.apply_settings(payload))
            elif path == "/api/measure":
                self.send_json(controller.measure())
            elif path == "/api/raw":
                command = str(payload.get("command", "")).strip()
                if not command:
                    raise ValueError("Missing command")
                self.send_json(controller.send_raw(command))
            else:
                self.send_error(404)
        except Exception as exc:
            self.send_json({"ok": False, "error": str(exc)}, status=500)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_no_cache_headers()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_no_cache_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")

    def log_message(self, fmt, *args):
        print("%s - - [%s] %s" % (self.address_string(), self.log_date_time_string(), fmt % args))


def main():
    parser = argparse.ArgumentParser(description="HTTP GUI for Thorlabs IPM5300/TXP polarimeter")
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--http-port", type=int, default=8765)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.bind, args.http_port), IpmRequestHandler)
    print(f"Serving IPM GUI at http://{args.bind}:{args.http_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        controller.disconnect()
        server.server_close()


if __name__ == "__main__":
    main()
