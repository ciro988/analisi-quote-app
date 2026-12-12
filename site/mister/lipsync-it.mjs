/**
* Italian lip-sync processor for TalkingHead (WINPULSE).
* Italian is almost phonetic: letters map to Oculus visemes, with a few digraphs.
*/
class LipsyncIt {
  constructor() {
    this.visemes = {
      'a': 'aa', 'e': 'E', 'i': 'I', 'o': 'O', 'u': 'U',
      'b': 'PP', 'c': 'kk', 'd': 'DD', 'f': 'FF', 'g': 'kk', 'h': '', 'j': 'I', 'k': 'kk',
      'l': 'nn', 'm': 'PP', 'n': 'nn', 'p': 'PP', 'q': 'kk', 'r': 'RR', 's': 'SS', 't': 'DD',
      'v': 'FF', 'w': 'U', 'x': 'SS', 'y': 'I', 'z': 'SS'
    };
    this.visemeDurations = { 'aa': 0.95, 'E': 0.90, 'I': 0.92, 'O': 0.96, 'U': 0.95, 'PP': 1.08, 'SS': 1.23, 'DD': 1.05, 'FF': 1.00, 'kk': 1.21, 'nn': 0.88, 'RR': 0.88, 'CH': 1.1, 'sil': 1 };
    this.specialDurations = { ' ': 1, ',': 3, '-': 0.5 };
    this.units = ['zero', 'uno', 'due', 'tre', 'quattro', 'cinque', 'sei', 'sette', 'otto', 'nove', 'dieci', 'undici', 'dodici', 'tredici', 'quattordici', 'quindici', 'sedici', 'diciassette', 'diciotto', 'diciannove'];
    this.tens = ['', '', 'venti', 'trenta', 'quaranta', 'cinquanta', 'sessanta', 'settanta', 'ottanta', 'novanta'];
    this.symbols = { '%': 'per cento', '€': 'euro', '&': 'e', '+': 'più', '$': 'dollari', '@': 'a' };
    this.symbolsReg = /[%€&\+\$@]/g;
  }

  intToWords(n) {
    if (n < 20) return this.units[n];
    if (n < 100) { const t = this.tens[Math.floor(n / 10)], u = n % 10; return u === 0 ? t : (u === 1 || u === 8 ? t.slice(0, -1) : t) + this.units[u]; }
    if (n < 1000) { const h = Math.floor(n / 100), r = n % 100; return (h === 1 ? 'cento' : this.units[h] + 'cento') + (r ? this.intToWords(r) : ''); }
    if (n < 1000000) { const k = Math.floor(n / 1000), r = n % 1000; return (k === 1 ? 'mille' : this.intToWords(k) + 'mila') + (r ? this.intToWords(r) : ''); }
    return String(n);
  }

  numberToItalianWords(x) {
    const parts = String(x).split('.');
    const n = parseInt(parts[0], 10);
    if (!Number.isFinite(n)) return x;
    let w = this.intToWords(n);
    if (parts[1]) w += ' virgola ' + [...parts[1]].map(d => this.units[+d]).join(' ');
    return w;
  }

  preProcessText(s) {
    return s.replace(/[#_*\'\":;]/g, ' ')
      .replace(this.symbolsReg, symbol => ' ' + this.symbols[symbol] + ' ')
      .replace(/(\d),(\d)/g, '$1.$2')
      .replace(/\d+(\.\d+)?/g, m => this.numberToItalianWords(m))
      .replace(/\s+/g, ' ')
      .normalize('NFD').replace(/[̀-ͯ]/g, '').normalize('NFC')
      .trim();
  }

  wordsToVisemes(w) {
    const o = { words: w, visemes: [], times: [], durations: [] };
    let t = 0;
    const s = w.toLowerCase();
    const push = v => {
      if (!v) return;
      const d = this.visemeDurations[v] || 1;
      if (o.visemes.length && o.visemes[o.visemes.length - 1] === v) { o.durations[o.durations.length - 1] += 0.7 * d; t += 0.7 * d; }
      else { o.visemes.push(v); o.times.push(t); o.durations.push(d); t += d; }
    };
    for (let i = 0; i < s.length; i++) {
      const c = s[i], n = s[i + 1] || '', n2 = s[i + 2] || '';
      if (c === 's' && n === 'c' && (n2 === 'e' || n2 === 'i')) { push('CH'); i += 1; continue; }      // sce, sci
      if ((c === 'c' || c === 'g') && (n === 'e' || n === 'i')) { push(c === 'c' ? 'CH' : 'CH'); continue; } // ce, ci, ge, gi
      if ((c === 'c' || c === 'g') && n === 'h') { push('kk'); i += 1; continue; }                        // ch, gh
      if (c === 'g' && n === 'n') { push('nn'); i += 1; continue; }                                       // gn
      if (c === 'g' && n === 'l' && n2 === 'i') { push('I'); i += 1; continue; }                           // gli
      if (c === 'q' && n === 'u') { push('kk'); push('U'); i += 1; continue; }                           // qu
      if (this.visemes[c] !== undefined) push(this.visemes[c]);
      else t += this.specialDurations[c] || 0;
    }
    return o;
  }
}

export { LipsyncIt };
