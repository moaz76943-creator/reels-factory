// Tiny argument parser: --key value, --key=value, --flag, -o value, positional args.
export function parseArgs(argv, { boolean = [], alias = {} } = {}) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    let a = argv[i];
    if (a === '--') { out._.push(...argv.slice(i + 1)); break; }
    if (a.startsWith('--') || (a.startsWith('-') && a.length === 2 && isNaN(Number(a)))) {
      let key = a.replace(/^-+/, '');
      let val;
      const eq = key.indexOf('=');
      if (eq >= 0) { val = key.slice(eq + 1); key = key.slice(0, eq); }
      key = alias[key] || key;
      key = key.replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      if (key.startsWith('no') && key.length > 2 && val === undefined && boolean.includes(key[2].toLowerCase() + key.slice(3))) { out[key[2].toLowerCase() + key.slice(3)] = false; continue; }
      if (val === undefined) {
        if (boolean.includes(key)) val = true;
        else if (i + 1 < argv.length && !(argv[i + 1].startsWith('--') || (argv[i + 1].startsWith('-') && argv[i + 1].length === 2 && isNaN(Number(argv[i + 1]))))) val = argv[++i];
        else val = true;
      }
      out[key] = val;
    } else out._.push(a);
  }
  return out;
}

/** --scale: a number (2, 1.5) or a fraction ("4/3": 1440p from a 1080p layout). */
export function parseScale(v) {
  if (v == null || v === '' || v === true) return 1;
  const m = typeof v === 'number' ? null : /^\s*(\d*\.?\d+)\s*(?:\/\s*(\d*\.?\d+))?\s*x?\s*$/i.exec(String(v));
  const n = typeof v === 'number' ? v : m ? parseFloat(m[1]) / (m[2] ? parseFloat(m[2]) : 1) : NaN;
  if (!(n > 0) || !isFinite(n)) throw new Error(`Bad --scale "${v}". Use a number like 2 or 1.5, or a fraction like 4/3.`);
  return n;
}

/**
 * A time flag: seconds (1.5, 1.5s) or frames (45f, needs fps). Throws on anything else, so a typo is an error and not
 * a silent time of 0 or NaN (check --at 5f gave a false all-clear).
 * @param {any} v
 * @param {number | null} fps
 * @param {string} flag the flag's name, for the message
 * @returns {number}
 */
export function parseTime(v, fps, flag) {
  if (typeof v === 'number' && Number.isFinite(v)) return v;
  const m = /^\s*([-+]?(?:\d*\.\d+|\d+\.?\d*))\s*(s|f)?\s*$/i.exec(String(v));
  if (!m) throw new Error(`Bad ${flag} "${v}": use seconds (1.5 or 1.5s) or frames (45f).`);
  const n = parseFloat(m[1]);
  if (m[2] && m[2].toLowerCase() === 'f') {
    if (!fps) throw new Error(`Bad ${flag} "${v}": frames need the video's frame rate here; use seconds.`);
    return n / fps;
  }
  return n;
}
