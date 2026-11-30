const {open} = require('node:fs/promises');
const {setTimeout: delay} = require('node:timers/promises');
const {domainToASCII} = require('node:url');

const SERVERS = {
  holyworld: ['holyworld.ru', 'holyworld.me'],
  funtime: ['funtime.su'],
};
const MAX_TAIL_BYTES = 64 * 1024;
const MAX_LINE_BYTES = 4096;
const SYSTEM_CHAT = '[System] [CHAT] ';
const CONNECTING = 'Connecting to ';
const CLIENT_DISCONNECT = 'Client disconnected with reason: ';
const CONNECT_FAILED = "Couldn't connect to server";
const INTEGRATED_START = 'Starting integrated minecraft server version ';
const CLIENT_STOP = 'Stopping!';
const GUI_DISCONNECT = 'Trying to return to in-game GUI during disconnection';
const BOUNDARY_MARKERS = [CONNECTING, CLIENT_DISCONNECT, CONNECT_FAILED, INTEGRATED_START, CLIENT_STOP, GUI_DISCONNECT]
  .map(text => Buffer.from(text));
const SYSTEM_MARKER = Buffer.from(SYSTEM_CHAT);
const EMPTY_BUFFER = Buffer.alloc(0);

function normalizeHost(address) {
  if (typeof address !== 'string' || address.length > 253) return '';
  const parts = address.trim().toLowerCase().split(':');
  if (parts.length > 2 || (parts.length === 2 && !validPort(parts[1]))) return '';
  const hostname = parts[0].replace(/\.$/, '');
  if (!hostname || /[\s\p{C}/\\@#?%]/u.test(hostname)) return '';
  const ascii = domainToASCII(hostname);
  if (/^[\x00-\x7f]+$/.test(hostname) && ascii !== hostname) return '';
  if (ascii.length > 253 || !ascii.split('.').every(label => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label))) return '';
  return ascii;
}

function validPort(port) {
  return /^\+?\d+$/.test(port) && Number(port) >= 1 && Number(port) <= 65535;
}

function clean(value) {
  if (typeof value !== 'string') return '';
  let output = '';
  for (let index = 0; index < Math.min(value.length, 1024) && output.length < 192; index++) {
    if (value[index] === '§' && index + 1 < value.length) {
      index++;
      continue;
    }
    const code = value.charCodeAt(index);
    if (code >= 32 && code !== 127) output += value[index];
  }
  return output.trim();
}

function prepareRules(settings) {
  return Object.fromEntries(Object.keys(SERVERS).map(server => {
    const values = settings?.[server];
    const aliases = typeof values?.aliases === 'string' && values.aliases.length <= 192
      ? values.aliases.split(',').map(normalizeHost).filter(Boolean) : [];
    return [server, {
      enabled: values?.enabled === true && values.chat !== false,
      aliases,
      eventPrefix: clean(values?.eventPrefix),
      timerPrefix: clean(values?.timerPrefix),
      regionPrefix: clean(values?.regionPrefix),
      notifications: values?.notifications !== false,
    }];
  }));
}

function matchingServer(host, rules) {
  if (!host) return null;
  return Object.keys(SERVERS).find(server => rules[server].enabled && (
    SERVERS[server].some(root => host === root || host.endsWith(`.${root}`)) || rules[server].aliases.includes(host)
  )) ?? null;
}

function parseLogLine(line) {
  if (typeof line !== 'string' || line.length > MAX_LINE_BYTES) return null;
  const record = /^\[\d{2}:\d{2}:\d{2}\] \[([^\]]+)\/(INFO|WARN|ERROR)\]: ([^\r\n]*)\r?$/.exec(line);
  if (!record) return null;
  const [, thread, level, text] = record;
  if (thread === 'Render thread' && level === 'INFO') {
    if (text.startsWith(CONNECTING)) {
      const target = /^([^,\s]+), (\d{1,5})$/.exec(text.slice(CONNECTING.length));
      const host = target && validPort(target[2]) ? normalizeHost(target[1]) : '';
      return {type: 'connection', host};
    }
    if (text.startsWith(SYSTEM_CHAT)) return {type: 'system', text: text.slice(SYSTEM_CHAT.length)};
  }
  if ((thread === 'Render thread' || /^Netty Client IO #\d+$/.test(thread)) && text.startsWith(CLIENT_DISCONNECT)) {
    return {type: 'disconnect'};
  }
  if (/^Server Connector #\d+$/.test(thread) && text === CONNECT_FAILED) return {type: 'disconnect'};
  if (thread === 'Server thread' && level === 'INFO' && text.startsWith(INTEGRATED_START)) return {type: 'disconnect'};
  if (thread === 'Render thread' && (text === CLIENT_STOP || text === GUI_DISCONNECT)) return {type: 'disconnect'};
  return null;
}

function after(text, prefix) {
  return prefix && text.startsWith(prefix) ? text.slice(prefix.length).trim() : '';
}

function parseTimer(payload) {
  const space = payload.indexOf(' ');
  const token = space < 0 ? payload : payload.slice(0, space);
  if (!token || token.length > 8 || !/^[+-]?\d+(?::[+-]?\d+)?$/.test(token)) return null;
  const [first, second] = token.split(':').map(Number);
  if (second !== undefined && (first < 0 || second < 0 || second > 59)) return null;
  const seconds = second === undefined ? first : first * 60 + second;
  if (seconds < 0 || seconds > 86400) return null;
  const label = space < 0 ? '' : payload.slice(space + 1).trim();
  return {seconds, label: label || 'Received timer'};
}

function createServerLogState(settings) {
  let rules = prepareRules(settings);
  let host = '';
  let server = null;
  let event = '';
  let region = '';
  const recent = new Map();
  const timers = new Map();

  function clearReadings() {
    event = '';
    region = '';
    recent.clear();
    timers.clear();
  }

  function updateRules(settings) {
    const nextRules = prepareRules(settings);
    const nextServer = matchingServer(host, nextRules);
    if (nextServer !== server || (server && ['eventPrefix', 'timerPrefix', 'regionPrefix']
      .some(key => rules[server][key] !== nextRules[server][key]))) clearReadings();
    rules = nextRules;
    server = nextServer;
  }

  function connect(nextHost) {
    host = nextHost;
    server = matchingServer(host, rules);
    clearReadings();
  }

  function consume(line, now = Date.now(), history = false) {
    const record = parseLogLine(line);
    if (!record) return null;
    if (record.type === 'connection') connect(record.host);
    if (record.type === 'disconnect') connect('');
    if (record.type !== 'system' || history || !server) return null;

    const text = clean(record.text);
    const config = rules[server];
    const nextEvent = after(text, config.eventPrefix);
    const nextRegion = after(text, config.regionPrefix);
    const timer = parseTimer(after(text, config.timerPrefix));
    if ((!nextEvent && !nextRegion && !timer) || now - (recent.get(text) ?? -Infinity) < 2000) return null;

    recent.set(text, now);
    if (recent.size > 32) recent.delete(recent.keys().next().value);
    const eventChanged = nextEvent && event !== nextEvent;
    if (nextEvent) event = nextEvent;
    if (nextRegion) region = nextRegion;
    if (timer) {
      timers.set(timer.label, now + timer.seconds * 1000);
      if (timers.size > 8) timers.delete(timers.keys().next().value);
    }
    if (!config.notifications || (!timer && !eventChanged)) return null;
    return {kind: timer ? 'timer' : 'event', text};
  }

  function snapshot(now = Date.now()) {
    const activeTimers = [];
    for (const [label, until] of timers) {
      if (until <= now) timers.delete(label);
      else activeTimers.push({label, remaining: Math.ceil((until - now) / 1000), until});
    }
    return {server, host: server ? host : '', event, region, timers: activeTimers, notification: null};
  }

  return {consume, updateRules, snapshot, reset: () => connect('')};
}

function possibleRecord(bytes, history) {
  const split = bytes.indexOf(']: ');
  if (split < 0 || split > 85) return false;
  const start = split + 3;
  const has = marker => bytes.subarray(start, start + marker.length).equals(marker);
  return BOUNDARY_MARKERS.some(has) || (!history && has(SYSTEM_MARKER));
}

function lineReader(discardPartial = false) {
  let partial = EMPTY_BUFFER;
  return (bytes, onLine, history = false) => {
    let start = 0;
    for (let end = bytes.indexOf(10); end !== -1; end = bytes.indexOf(10, start)) {
      const segment = bytes.subarray(start, end);
      if (!discardPartial && partial.length + segment.length <= MAX_LINE_BYTES) {
        const complete = partial.length ? Buffer.concat([partial, segment]) : segment;
        if (possibleRecord(complete, history)) onLine(complete.toString('utf8'));
      }
      partial = EMPTY_BUFFER;
      discardPartial = false;
      start = end + 1;
    }
    const remainder = bytes.subarray(start);
    if (discardPartial || partial.length + remainder.length > MAX_LINE_BYTES) {
      discardPartial = true;
      partial = EMPTY_BUFFER;
    } else if (remainder.length) {
      partial = Buffer.concat([partial, remainder]);
    }
  };
}

async function readBytes(handle, start, length) {
  const buffer = Buffer.allocUnsafe(length);
  let total = 0;
  while (total < length) {
    const {bytesRead} = await handle.read(buffer, total, length - total, start + total);
    if (!bytesRead) break;
    total += bytesRead;
  }
  return buffer.subarray(0, total);
}

async function watchServerLog({path, rules, onUpdate, onError = () => {}, valid = () => true, interval = 200}) {
  const controller = new AbortController();
  const {signal} = controller;
  const active = () => !signal.aborted && valid();
  const settings = typeof rules === 'function' ? rules : () => rules;
  const state = createServerLogState(settings());
  let identity = '';
  let offset = 0;
  let readLines = lineReader();
  let lastView = '';

  function publish(notification = null) {
    if (!active()) return;
    const view = state.snapshot();
    const signature = JSON.stringify(view);
    if (signature === lastView && !notification) return;
    lastView = signature;
    onUpdate({...view, notification});
  }

  async function poll() {
    state.updateRules(settings());
    let handle;
    try {
      handle = await open(path, 'r');
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      identity = '';
      state.reset();
      publish();
      return;
    }
    try {
      const file = await handle.stat();
      if (!file.isFile()) throw new Error('The Minecraft log path is not a file.');
      const fileId = `${file.dev}:${file.ino}:${file.birthtimeMs}`;
      const resync = identity !== fileId || file.size < offset || file.size - offset > MAX_TAIL_BYTES;
      if (resync) {
        const start = Math.max(0, file.size - MAX_TAIL_BYTES);
        const history = await readBytes(handle, start, file.size - start);
        state.reset();
        if (active()) lineReader(start > 0)(history, line => state.consume(line, Date.now(), true), true);
        readLines = lineReader(history.length > 0 && history.at(-1) !== 10);
        identity = fileId;
        offset = start + history.length;
      } else if (file.size > offset) {
        const appended = await readBytes(handle, offset, file.size - offset);
        offset += appended.length;
        readLines(appended, line => {
          if (!active()) return;
          const notification = state.consume(line);
          if (notification) publish(notification);
        });
      }
      publish();
    } finally {
      await handle.close();
    }
  }

  if (active()) await poll();
  const finished = (async () => {
    try {
      while (active()) {
        await delay(interval, null, {signal});
        if (active()) await poll();
      }
    } catch (error) {
      if (active()) {
        state.reset();
        publish();
        onError(error);
      }
    }
  })();
  return () => {
    controller.abort();
    return finished;
  };
}

module.exports = {createServerLogState, normalizeHost, parseLogLine, watchServerLog};
