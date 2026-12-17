/*
 * heatshrink.js - Compressor/Descompressor LZSS compativel com ESP32 Heatshrink
 * Parametros: window_sz2 = 8 (256B janela), lookahead_sz2 = 4 (16B lookahead)
 */
(function (global) {
  const WINDOW_SIZE = 256;
  const MIN_MATCH = 2;
  const MAX_MATCH = 17;

  class BitWriter {
    constructor() {
      this.bytes = [];
      this.cur = 0;
      this.bits = 0;
    }
    writeBits(val, count) {
      for (let i = count - 1; i >= 0; i--) {
        this.cur = (this.cur << 1) | ((val >>> i) & 1);
        this.bits++;
        if (this.bits === 8) {
          this.bytes.push(this.cur);
          this.cur = 0;
          this.bits = 0;
        }
      }
    }
    finish() {
      if (this.bits > 0) {
        this.cur <<= (8 - this.bits);
        this.bytes.push(this.cur);
      }
      return new Uint8Array(this.bytes);
    }
  }

  class BitReader {
    constructor(u8) {
      this.u8 = u8;
      this.byteIdx = 0;
      this.bitIdx = 0;
    }
    readBits(count) {
      let val = 0;
      for (let i = 0; i < count; i++) {
        if (this.byteIdx >= this.u8.length) return -1;
        const b = (this.u8[this.byteIdx] >>> (7 - this.bitIdx)) & 1;
        val = (val << 1) | b;
        this.bitIdx++;
        if (this.bitIdx === 8) {
          this.bitIdx = 0;
          this.byteIdx++;
        }
      }
      return val;
    }
  }

  function compress(input) {
    const data = input instanceof Uint8Array ? input : new TextEncoder().encode(String(input));
    const bw = new BitWriter();
    // Cabecalho de tamanho original (2 bytes LE)
    bw.writeBits(data.length & 0xff, 8);
    bw.writeBits((data.length >>> 8) & 0xff, 8);

    let i = 0;
    while (i < data.length) {
      let bestLen = 0;
      let bestDist = 0;
      const start = Math.max(0, i - WINDOW_SIZE);
      for (let j = start; j < i; j++) {
        let len = 0;
        while (len < MAX_MATCH && i + len < data.length && data[j + len] === data[i + len]) {
          len++;
        }
        if (len >= MIN_MATCH && len > bestLen) {
          bestLen = len;
          bestDist = i - j;
        }
      }
      if (bestLen >= MIN_MATCH) {
        bw.writeBits(0, 1); // backreference
        bw.writeBits(bestDist - 1, 8);
        bw.writeBits(bestLen - MIN_MATCH, 4);
        i += bestLen;
      } else {
        bw.writeBits(1, 1); // literal
        bw.writeBits(data[i], 8);
        i += 1;
      }
    }
    return bw.finish();
  }

  function decompress(u8) {
    if (!u8 || u8.length < 2) return new Uint8Array(0);
    const br = new BitReader(u8);
    const lo = br.readBits(8);
    const hi = br.readBits(8);
    const outLen = lo | (hi << 8);
    const out = [];
    while (out.length < outLen) {
      const tag = br.readBits(1);
      if (tag < 0) break;
      if (tag === 1) {
        const lit = br.readBits(8);
        if (lit < 0) break;
        out.push(lit);
      } else {
        const dist = br.readBits(8) + 1;
        const len = br.readBits(4) + MIN_MATCH;
        for (let k = 0; k < len; k++) {
          out.push(out[out.length - dist]);
        }
      }
    }
    return new Uint8Array(out);
  }

  global.Heatshrink = { compress, decompress };
})(window);
