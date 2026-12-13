const TOKENS = /\/\/[^\n]*|\/\*[\s\S]*?\*\/|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`|(?<=(?:[(,=:[!&|?{};]|=>|\breturn|\btypeof)\s*)\/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n[])+\/[a-z]*/g;
const EXPR = /\$\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}|[^\n]/g;
const mask = (text) => text.replace(TOKENS, (t) => (t[0] === '`' ? t.replace(EXPR, (m, code) => (code === undefined ? ' ' : `  ${code} `)) : t.replace(/[^\n]/g, ' ')));
const escape = (name) => name.replace(/\$/g, '\\$');
const used = (name, code) => (code.match(new RegExp(`(?:(?<=\\.\\.\\.)|(?<![\\w$.]))${escape(name)}(?![\\w$])`, 'g')) || []).length;
const split = (list, keep) => list.split(',').map((p) => p.trim().replace(/\s*=.*$/, '').split(/\s*:\s*|\s+as\s+/).at(keep)).filter(Boolean);

const siblings = (rest) => {
  const out = [];
  let depth = 0;
  let last = '';
  for (let i = 0; i < rest.length; i++) {
    const c = rest[i];
    if (!depth && (c === ';' || (c === '\n' && last !== ','))) break;
    if ('([{'.includes(c)) depth++;
    else if (')]}'.includes(c)) depth--;
    else if (c === ',' && !depth) out.push(rest.slice(i + 1).match(/^\s*([\w$]+)\s*=/)?.[1]);
    if (c.trim()) last = c;
  }
  return out.filter(Boolean);
};

const importedFrom = (file, text, code) => {
  const got = new Set();
  const read = (source, at, each) => {
    for (const m of code.matchAll(new RegExp(source, 'dg'))) {
      const [a, b] = m.indices[at];
      if (text.slice(a, b).match(/['"]([^'"]+)['"]/)?.[1].split('/').pop() === file) each(m);
    }
  };
  const names = (m) => split(m[1], 0).forEach((n) => got.add(n));
  const members = (m) => { for (const [, name] of code.matchAll(new RegExp(String.raw`(?<![\w$.])${escape(m[1])}\.(\w+)`, 'g'))) got.add(name); };
  read(String.raw`import\s*(?:[\w$]+\s*,\s*)?\{([^{}]*)\}\s*from(\s*)`, 2, names);
  read(String.raw`\{([^{}]*)\}\s*=\s*await\s+import\s*\((\s*)\)`, 2, names);
  read(String.raw`\(\s*await\s+import\s*\((\s*)\)\s*\)\.(\w+)`, 1, (m) => got.add(m[2]));
  read(String.raw`import\s*\*\s*as\s+([\w$]+)\s+from(\s*)`, 2, members);
  read(String.raw`(?:const|let)\s+([\w$]+)\s*=\s*await\s+import\s*\((\s*)\)`, 2, members);
  return got;
};

export const deadHelpers = (files) => {
  const found = [];
  const codes = Object.fromEntries(Object.entries(files).map(([f, text]) => [f, mask(text)]));
  for (const [file, text] of Object.entries(files)) {
    const code = codes[file];
    const taken = new Set(Object.keys(files).filter((f) => f !== file).flatMap((f) => [...importedFrom(file, files[f], codes[f])]));
    const check = (exp, name) => {
      if (used(name, code) === 1 && !(exp && taken.has(name))) found.push(`${file}: delete ${name}, nothing uses it`);
      else if (exp && !taken.has(name)) found.push(`${file}: drop the export on ${name}, no test file imports it`);
    };
    for (const m of code.matchAll(/^(export )?(?:async\s+)?(?:(?:const|let|var)\s+|function\s*\*?\s*)([\w$]+)/gm)) {
      check(m[1], m[2]);
      siblings(code.slice(m.index + m[0].length)).forEach((name) => check(m[1], name));
    }
    for (const [, exp, list] of code.matchAll(/^(export )?(?:const|let|var)\s*[{[]([^{}[\]]*)[}\]]\s*=/gm)) split(list, -1).forEach((name) => check(exp, name));
    for (const [, def, list, ns] of code.matchAll(/^import\s*(?:([\w$]+)\s*,?\s*)?(?:\{([^{}]*)\}|\*\s*as\s+([\w$]+))?\s*from/gm)) [def, ...(list ? split(list, -1) : []), ns].filter(Boolean).forEach((name) => check(undefined, name));
  }
  return found;
};
