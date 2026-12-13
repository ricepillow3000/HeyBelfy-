const TOKENS = /\/\/[^\n]*|\/\*[\s\S]*?\*\/|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`|(?<=[(,=:[!&|?{};]\s*)\/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n[])+\/[a-z]*/g;
const noComments = (text) => text.replace(TOKENS, (t) => (t[0] === '/' && (t[1] === '/' || t[1] === '*') ? ' ' : t));
const noStrings = (text) => noComments(text).replace(TOKENS, (t) => (t[0] === '`' ? [...t.matchAll(/\$\{([^{}]*)\}/g)].map((m) => ` ${m[1]} `).join('') : ' '));
const escape = (name) => name.replace(/\$/g, '\\$');
const used = (name, code) => (code.match(new RegExp(`(?:(?<=\\.\\.\\.)|(?<![\\w$.]))${escape(name)}(?![\\w$])`, 'g')) || []).length;
const SPEC = String.raw`\s*['"]([^'"]+)['"]\s*`;
const split = (list, keep) => list.split(',').map((p) => p.trim().replace(/\s*=.*$/, '').split(/\s*:\s*|\s+as\s+/).at(keep)).filter(Boolean);

const importedFrom = (file, text) => {
  const code = noComments(text);
  const from = (spec) => spec.split('/').pop() === file;
  const got = new Set();
  for (const [, list, spec] of code.matchAll(new RegExp(String.raw`import\s*\{([^{}]*)\}\s*from${SPEC}`, 'g'))) if (from(spec)) split(list, 0).forEach((n) => got.add(n));
  for (const [, list, spec] of code.matchAll(new RegExp(String.raw`\{([^{}]*)\}\s*=\s*await import\(${SPEC}\)`, 'g'))) if (from(spec)) split(list, 0).forEach((n) => got.add(n));
  for (const [, spec, name] of code.matchAll(new RegExp(String.raw`\(\s*await import\(${SPEC}\)\s*\)\.(\w+)`, 'g'))) if (from(spec)) got.add(name);
  const spaces = [...code.matchAll(new RegExp(String.raw`import\s*\*\s*as\s+(\w+)\s+from${SPEC}`, 'g')), ...code.matchAll(new RegExp(String.raw`(?:const|let)\s+(\w+)\s*=\s*await import\(${SPEC}\)`, 'g'))];
  for (const [, ns, spec] of spaces) if (from(spec)) for (const [, name] of code.matchAll(new RegExp(String.raw`(?<![\w$.])${escape(ns)}\.(\w+)`, 'g'))) got.add(name);
  return got;
};

export const deadHelpers = (files) => {
  const found = [];
  for (const [file, text] of Object.entries(files)) {
    const code = noStrings(text);
    const taken = new Set(Object.entries(files).filter(([f]) => f !== file).flatMap(([, other]) => [...importedFrom(file, other)]));
    const check = (exp, name) => {
      if (used(name, code) === 1 && !(exp && taken.has(name))) found.push(`${file}: delete ${name}, nothing uses it`);
      else if (exp && !taken.has(name)) found.push(`${file}: drop the export on ${name}, no test file imports it`);
    };
    for (const [, exp, name] of code.matchAll(/^(export )?(?:async\s+)?(?:(?:const|let|var)\s+|function\s*\*?\s*)([\w$]+)/gm)) check(exp, name);
    for (const [, exp, list] of code.matchAll(/^(export )?(?:const|let|var)\s*[{[]([^{}[\]]*)[}\]]\s*=/gm)) split(list, -1).forEach((name) => check(exp, name));
  }
  return found;
};
