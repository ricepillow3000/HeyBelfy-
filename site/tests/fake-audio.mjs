class Param {
  calls = [];
  rec(...a) { this.calls.push(a); return this; }
  set value(v) { this.calls.push(['value', v]); }
  setValueAtTime(v, t) { return this.rec('set', v, t); }
  linearRampToValueAtTime(v, t) { return this.rec('lin', v, t); }
  exponentialRampToValueAtTime(v, t) {
    if (Math.abs(v) < 1.17549435e-38) throw new RangeError(`the float target value (${v}) is not allowed`);
    return this.rec('exp', v, t);
  }
  setTargetAtTime(v, t, k) { return this.rec('target', v, t, k); }
}
class Node {
  out = [];
  connect(n) { this.out.push(n); return n; }
}
export class Osc extends Node {
  frequency = new Param(); starts = []; stops = [];
  start(t) { this.starts.push(t); }
  stop(t) { this.stops.push(t); }
}
export class Buf extends Osc {
  offsets = [];
  start(t, offset) { this.starts.push(t); this.offsets.push(offset); }
}
export class Gain extends Node { gain = new Param(); }
export class Filter extends Node { frequency = new Param(); Q = new Param(); }
export class FakeCtx {
  currentTime = 10; sampleRate = 44100; state = 'suspended'; resumed = 0; nodes = [];
  destination = new Node();
  make(N) { const n = new N(); this.nodes.push(n); return n; }
  createOscillator() { return this.make(Osc); }
  createBufferSource() { return this.make(Buf); }
  createGain() { return this.make(Gain); }
  createBiquadFilter() { return this.make(Filter); }
  createBuffer(ch, len, rate) { return { duration: len / rate, getChannelData: () => new Float32Array(len) }; }
  resume() { this.resumed++; this.state = 'running'; return Promise.resolve(); }
}
export const memory = (first) => {
  const data = first ? { 'heybelfy-sound': first } : {};
  return { data, getItem: (k) => data[k] ?? null, setItem: (k, v) => { data[k] = v; } };
};
