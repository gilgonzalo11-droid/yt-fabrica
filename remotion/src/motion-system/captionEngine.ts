import type { CharacterId, SceneSegment, WordTimestamp } from '../types/master';
import type {
  CaptionConfig,
  CaptionPage,
  NormalizedCaptionWord,
  SemanticImportance,
  TimingSourceKind,
} from './types';

const CONNECTORS_ES = new Set([
  'a', 'al', 'con', 'contra', 'de', 'del', 'desde', 'en', 'entre', 'hacia', 'hasta',
  'para', 'por', 'según', 'sin', 'sobre', 'tras', 'y', 'o', 'u', 'ni', 'pero', 'sino',
  'que', 'el', 'la', 'los', 'las', 'un', 'una', 'unos', 'unas', 'lo', 'le', 'les',
  'me', 'te', 'se', 'nos', 'tu', 'tus', 'su', 'sus', 'mi', 'mis', 'vos', 'es', 'son', 'fue',
]);

const IMPACT_WORDS_ES = new Set([
  'nunca', 'siempre', 'hoy', 'ahora', 'mañana', 'trampa', 'verdad', 'sistema', 'disciplina',
  'cerebro', 'dopamina', 'hábito', 'hábitos', 'reinicia', 'bucle', 'silencio', 'decisión',
  'foco', 'miedo', 'control', 'cambio', 'tiempo', 'energía', 'error', 'mito', 'real', 'acción',
]);

export const formatTimestampLabel = (ms: number): string => {
  const safe = Math.max(0, Math.round(ms));
  const totalSec = Math.floor(safe / 1000);
  const mins = Math.floor(totalSec / 60);
  const secs = totalSec % 60;
  const remMs = safe % 1000;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}.${String(remMs).padStart(3, '0')}`;
};

const formatSrtTimestamp = (ms: number): string => {
  const safe = Math.max(0, Math.round(ms));
  const h = Math.floor(safe / 3600000);
  const m = Math.floor((safe % 3600000) / 60000);
  const s = Math.floor((safe % 60000) / 1000);
  const rem = safe % 1000;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')},${String(rem).padStart(3, '0')}`;
};

const formatVttTimestamp = (ms: number): string => formatSrtTimestamp(ms).replace(',', '.');

const parseTimecodeToMsStrict = (raw: string): number | null => {
  const m = String(raw || '').trim().match(/^(?:(\d+):)?(\d{1,2}):(\d{1,2})[.,](\d{1,3})$/);
  if (!m) return null;
  const h = Number(m[1] || 0);
  const min = Number(m[2] || 0);
  const sec = Number(m[3] || 0);
  const ms = Number(String(m[4] || '0').padEnd(3, '0').slice(0, 3));
  if (![h, min, sec, ms].every(Number.isFinite) || min >= 60 || sec >= 60) return null;
  return h * 3600000 + min * 60000 + sec * 1000 + ms;
};

const extractFiniteMs = (msVal: unknown, secVal: unknown): number | null => {
  if (msVal !== undefined && msVal !== null && msVal !== '') {
    const n = Number(msVal);
    if (Number.isFinite(n) && n >= 0) return Math.round(n);
    return null;
  }
  if (secVal !== undefined && secVal !== null && secVal !== '') {
    const n = Number(secVal);
    if (Number.isFinite(n) && n >= 0) return Math.round(n * 1000);
    return null;
  }
  return null;
};

export interface CaptionValidationIssue {
  index: number;
  code: 'missing_timestamp' | 'invalid_number' | 'inverted_range' | 'out_of_order' | 'malformed_cue';
  detail: string;
}

export interface NormalizedCaptionReport {
  words: NormalizedCaptionWord[];
  issues: CaptionValidationIssue[];
  rejectedCount: number;
  degradedToPhraseOnly: boolean;
}

const extractPunctuation = (word: string): string => {
  const m = String(word || '').match(/[.,;:!?…]+$/);
  return m ? m[0] : '';
};

const classifyImportance = (
  text: string,
  explicitKeyword?: boolean,
  highlightedWords?: string[]
): SemanticImportance => {
  const clean = text.toLowerCase().replace(/[^a-záéíóúüñ0-9]/g, '');
  if (!clean) return 'low';
  if (highlightedWords && highlightedWords.some((w) => w.toLowerCase() === clean)) {
    return 'impact';
  }
  if (explicitKeyword) return 'impact';
  if (/\d/.test(clean) || IMPACT_WORDS_ES.has(clean)) return 'high';
  if (text.length >= 4 && text === text.toUpperCase() && /[A-ZÁÉÍÓÚÑ]/.test(text)) {
    return 'impact';
  }
  if (CONNECTORS_ES.has(clean) || clean.length <= 2) return 'low';
  return 'normal';
};

export interface RawWordLike {
  text: string;
  start_sec?: number;
  end_sec?: number;
  startMs?: number;
  endMs?: number;
  confidence?: number;
  speaker?: CharacterId;
  is_keyword?: boolean;
}

/**
 * Strictly validate and normalize word-level timestamps WITHOUT ever fabricating missing word timings.
 * - Rejects entries with missing/NaN/negative/inverted bounds and logs explicit diagnostics.
 * - If a fallback phrase interval [fallbackStartMs, fallbackEndMs] is supplied AND any word lacks
 *   valid timings, cleanly degrades the entire segment to honest `phrase_only` (zero invented words).
 */
export function normalizeAndValidateWordTimestamps(
  rawWords: RawWordLike[],
  options?: {
    speaker?: CharacterId;
    highlightedWords?: string[];
    groupId?: number;
    timingSource?: TimingSourceKind;
    fallbackStartMs?: number;
    fallbackEndMs?: number;
  }
): NormalizedCaptionReport {
  const groupId = options?.groupId ?? 0;
  const timingSource: TimingSourceKind = options?.timingSource ?? 'word_aligned';
  const issues: CaptionValidationIssue[] = [];
  const validRows: Array<{
    text: string;
    startMs: number;
    endMs: number;
    rw: RawWordLike;
  }> = [];
  const allTexts: string[] = [];
  let rejectedCount = 0;

  (rawWords || []).forEach((rw, rawIdx) => {
    const txt = String(rw?.text || '').trim();
    if (!txt) return;
    allTexts.push(txt);
    const startMs = extractFiniteMs(rw.startMs, rw.start_sec);
    const endMs = extractFiniteMs(rw.endMs, rw.end_sec);
    if (startMs === null || endMs === null) {
      rejectedCount += 1;
      issues.push({
        index: rawIdx,
        code: rw.startMs === undefined && rw.start_sec === undefined ? 'missing_timestamp' : 'invalid_number',
        detail: `Palabra "${txt}" sin timestamps numéricos válidos (no se inventan tiempos).`,
      });
      return;
    }
    if (endMs < startMs) {
      rejectedCount += 1;
      issues.push({
        index: rawIdx,
        code: 'inverted_range',
        detail: `Palabra "${txt}" tiene rango invertido (${startMs}ms > ${endMs}ms).`,
      });
      return;
    }
    validRows.push({ text: txt, startMs, endMs: Math.max(startMs + 40, endMs), rw });
  });

  // If word timestamps were incomplete AND caller gave an honest parent phrase span, degrade honestly to phrase_only
  const hasFallbackSpan =
    Number.isFinite(options?.fallbackStartMs) &&
    Number.isFinite(options?.fallbackEndMs) &&
    Number(options?.fallbackEndMs) > Number(options?.fallbackStartMs);

  if (rejectedCount > 0 && hasFallbackSpan && allTexts.length > 0) {
    const pStart = Math.max(0, Math.round(Number(options?.fallbackStartMs)));
    const pEnd = Math.max(pStart + 120, Math.round(Number(options?.fallbackEndMs)));
    const phraseWords: NormalizedCaptionWord[] = allTexts.map((txt, tIdx) => {
      const punct = extractPunctuation(txt);
      const imp = classifyImportance(txt, false, options?.highlightedWords);
      return {
        text: txt,
        index: tIdx,
        startMs: pStart,
        endMs: pEnd,
        timestampLabel: formatTimestampLabel(pStart),
        punctuation: punct,
        speaker: options?.speaker,
        emphasis: imp === 'impact' || imp === 'high',
        semanticImportance: imp,
        groupId,
        pageBreak: tIdx === allTexts.length - 1,
        timingSource: 'phrase_only',
      };
    });
    return { words: phraseWords, issues, rejectedCount, degradedToPhraseOnly: true };
  }

  // Detect & fix out-of-order valid words without inventing timings
  for (let i = 1; i < validRows.length; i++) {
    if (validRows[i].startMs < validRows[i - 1].startMs) {
      issues.push({
        index: i,
        code: 'out_of_order',
        detail: `Palabra "${validRows[i].text}" desordenada (${validRows[i].startMs}ms < ${validRows[i - 1].startMs}ms); reordenada cronológicamente.`,
      });
    }
  }
  validRows.sort((a, b) => a.startMs - b.startMs || a.endMs - b.endMs);

  const out: NormalizedCaptionWord[] = validRows.map((row, idx) => {
    const punct = extractPunctuation(row.text);
    const imp = classifyImportance(row.text, row.rw.is_keyword, options?.highlightedWords);
    return {
      text: row.text,
      index: idx,
      startMs: row.startMs,
      endMs: row.endMs,
      timestampLabel: formatTimestampLabel(row.startMs),
      confidence: row.rw.confidence,
      punctuation: punct,
      speaker: row.rw.speaker || options?.speaker,
      emphasis: imp === 'impact' || imp === 'high',
      semanticImportance: imp,
      groupId,
      pageBreak: /[.!?…]$/.test(punct),
      timingSource,
    };
  });

  return { words: out, issues, rejectedCount, degradedToPhraseOnly: false };
}

/**
 * Normalize real word-level timestamps (e.g. ``word_timestamps.json``) into the internal schema.
 * Never fabricates word timings; preserves exact millisecond boundaries and drops corrupt entries.
 */
export function normalizeWordTimestamps(
  rawWords: RawWordLike[],
  options?: {
    speaker?: CharacterId;
    highlightedWords?: string[];
    groupId?: number;
    timingSource?: TimingSourceKind;
    fallbackStartMs?: number;
    fallbackEndMs?: number;
  }
): NormalizedCaptionWord[] {
  return normalizeAndValidateWordTimestamps(rawWords, options).words;
}

/**
 * Normalize ``SceneSegment[]`` from ``MasterEditPlan`` honestly:
 * - If ``segment.word_timestamps`` has complete valid entries -> ``word_aligned`` mode.
 * - If ``word_timestamps`` is missing or incomplete -> ``phrase_only`` mode bound to the
 *   real segment interval [start_sec, end_sec] without faking per-word timestamps!
 */
export function normalizeSegmentsToCaptionWords(
  segments: SceneSegment[],
  highlightedWords?: string[]
): NormalizedCaptionWord[] {
  const all: NormalizedCaptionWord[] = [];
  let runningIdx = 0;

  segments.forEach((seg, segIdx) => {
    const segStartMs = Number.isFinite(Number(seg.start_sec)) ? Math.max(0, Math.round(Number(seg.start_sec) * 1000)) : 0;
    const segEndMs = Number.isFinite(Number(seg.end_sec)) ? Math.max(segStartMs + 120, Math.round(Number(seg.end_sec) * 1000)) : segStartMs + 120;

    if (Array.isArray(seg.word_timestamps) && seg.word_timestamps.length > 0) {
      const report = normalizeAndValidateWordTimestamps(seg.word_timestamps as WordTimestamp[], {
        speaker: seg.character_active,
        highlightedWords,
        groupId: segIdx,
        timingSource: 'word_aligned',
        fallbackStartMs: segStartMs,
        fallbackEndMs: segEndMs,
      });
      for (const w of report.words) {
        // P7 defensive guard: drop accidental boundary-duplicate words (same text & ~same timestamp)
        const prev = all[all.length - 1];
        if (
          prev &&
          prev.text.toLowerCase().replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '') ===
            w.text.toLowerCase().replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '') &&
          Math.abs(w.startMs - prev.startMs) <= 140
        ) {
          continue;
        }
        all.push({ ...w, index: runningIdx++ });
      }
      return;
    }
    // Honest phrase-only mode: never claim fake per-word timestamps!
    const phrase = String(seg.spoken_text || '').trim();
    if (!phrase) return;
    const tokens = phrase.split(/\s+/).filter(Boolean);
    tokens.forEach((tok, tIdx) => {
      const punct = extractPunctuation(tok);
      const imp = classifyImportance(tok, false, highlightedWords);
      all.push({
        text: tok,
        index: runningIdx++,
        startMs: segStartMs,
        endMs: segEndMs,
        timestampLabel: formatTimestampLabel(segStartMs),
        punctuation: punct,
        speaker: seg.character_active,
        emphasis: imp === 'impact' || imp === 'high',
        semanticImportance: imp,
        groupId: segIdx,
        pageBreak: tIdx === tokens.length - 1,
        timingSource: 'phrase_only',
      });
    });
  });

  return all;
}

/** Parse standard SubRip (.srt) text into phrase-level normalized caption entries (zero invented word times, malformed cues skipped). */
export function parseSrtToCaptions(srtContent: string, highlightedWords?: string[]): NormalizedCaptionWord[] {
  const blocks = String(srtContent || '').trim().split(/\r?\n\r?\n+/);
  const words: NormalizedCaptionWord[] = [];
  let runningIdx = 0;

  blocks.forEach((blk, groupId) => {
    const lines = blk.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    if (lines.length < 2) return;
    const tcLineIdx = lines.findIndex((l) => l.includes('-->'));
    if (tcLineIdx < 0) return;
    const parts = lines[tcLineIdx].split('-->');
    if (parts.length < 2) return;
    const rawStart = parts[0].trim().split(/\s+/)[0];
    const rawEnd = parts[1].trim().split(/\s+/)[0];
    const startMs = parseTimecodeToMsStrict(rawStart);
    const endMs = parseTimecodeToMsStrict(rawEnd);
    // Strict honesty: skip malformed or inverted SRT/VTT cues rather than fabricating 00:00:00,000
    if (startMs === null || endMs === null || endMs < startMs) return;
    const safeEnd = Math.max(startMs + 120, endMs);
    const text = lines.slice(tcLineIdx + 1).join(' ').replace(/<[^>]+>/g, '').trim();
    const tokens = text.split(/\s+/).filter(Boolean);
    tokens.forEach((tok, tIdx) => {
      const punct = extractPunctuation(tok);
      const imp = classifyImportance(tok, false, highlightedWords);
      words.push({
        text: tok,
        index: runningIdx++,
        startMs,
        endMs: safeEnd,
        timestampLabel: formatTimestampLabel(startMs),
        punctuation: punct,
        emphasis: imp === 'impact' || imp === 'high',
        semanticImportance: imp,
        groupId,
        pageBreak: tIdx === tokens.length - 1,
        timingSource: 'phrase_only',
      });
    });
  });

  return words;
}

/** Parse WebVTT (.vtt) text into phrase-level normalized caption entries. */
export function parseVttToCaptions(vttContent: string, highlightedWords?: string[]): NormalizedCaptionWord[] {
  const stripped = String(vttContent || '').replace(/^WEBVTT[^\n]*\n*/i, '');
  return parseSrtToCaptions(stripped, highlightedWords);
}

/** Estimate rendered pixel width of a word given fontSize so lines never overflow 16:9 safe area. */
const estimateWordPx = (word: string, fontSize: number): number =>
  Math.ceil(word.length * fontSize * 0.56 + fontSize * 0.42);

/**
 * Paginate normalized words into balanced, readable 16:9 subtitle pages with:
 * - Pixel width measurement & maxCharsPerLine guard
 * - Configurable maxLines
 * - Anti-orphan line balancing (avoids leaving a single hanging word on line 2)
 */
export function buildCaptionPages(
  words: NormalizedCaptionWord[],
  config: Pick<CaptionConfig, 'fontSize' | 'maxLines' | 'maxCharsPerLine'> & {
    singleNarratorMode?: boolean;
  },
  maxPixelWidth = 1440
): CaptionPage[] {
  if (!words.length) return [];
  const maxLines = Math.max(1, Math.min(3, config.maxLines || 2));
  const maxChars = Math.max(12, config.maxCharsPerLine || 34);
  const pages: CaptionPage[] = [];

  let curPageWords: NormalizedCaptionWord[] = [];
  let curLines: NormalizedCaptionWord[][] = [[]];
  let curLineChars = 0;
  let curLinePx = 0;

  const flushPage = () => {
    const cleanLines = curLines.filter((ln) => ln.length > 0);
    if (!cleanLines.length) return;
    // Anti-orphan & anti-dangling-connector balancing for balanced 2-line captions
    if (cleanLines.length === 2 && cleanLines[0].length >= 3) {
      const lastLine1 = cleanLines[0][cleanLines[0].length - 1];
      const lastClean = String(lastLine1?.text || '').toLowerCase().replace(/[^a-záéíóúüñ]/g, '');
      if (cleanLines[1].length === 1 || CONNECTORS_ES.has(lastClean)) {
        const moved = cleanLines[0].pop();
        if (moved) cleanLines[1].unshift(moved);
      }
    }
    const flat = cleanLines.flat();
    pages.push({
      pageIndex: pages.length,
      groupId: flat[0].groupId,
      startMs: flat[0].startMs,
      endMs: flat[flat.length - 1].endMs,
      speaker: flat[0].speaker,
      timingSource: flat.every((w) => w.timingSource === 'word_aligned') ? 'word_aligned' : 'phrase_only',
      lines: cleanLines,
      words: flat,
    });
    curPageWords = [];
    curLines = [[]];
    curLineChars = 0;
    curLinePx = 0;
  };

  for (let i = 0; i < words.length; i++) {
    const w = words[i];
    const prev = curPageWords[curPageWords.length - 1];
    // P7: Under a single master narrator, visual character changes must NOT split an active sentence mid-phrase.
    const speakerChanged =
      !config.singleNarratorMode && prev && w.speaker && prev.speaker && w.speaker !== prev.speaker;
    const largeGap = prev && w.startMs - prev.endMs > 850;
    const phraseGroupChanged =
      prev && prev.timingSource === 'phrase_only' && w.groupId !== prev.groupId;

    if (speakerChanged || largeGap || phraseGroupChanged) {
      flushPage();
    }

    const wPx = estimateWordPx(w.text, config.fontSize);
    const wChars = w.text.length + (curLineChars > 0 ? 1 : 0);
    const exceedsLine = curLineChars > 0 && (curLineChars + wChars > maxChars || curLinePx + wPx > maxPixelWidth);

    if (exceedsLine) {
      if (curLines.length >= maxLines) {
        flushPage();
      } else {
        curLines.push([]);
        curLineChars = 0;
        curLinePx = 0;
      }
    }

    curLines[curLines.length - 1].push(w);
    curPageWords.push(w);
    curLineChars += wChars;
    curLinePx += wPx;

    if (w.pageBreak && curPageWords.length >= 2) {
      flushPage();
    }
  }
  flushPage();
  return pages;
}

/** Export caption pages faithfully to SRT without losing millisecond accuracy. */
export function exportPagesToSrt(pages: CaptionPage[]): string {
  return pages
    .map((p, i) => {
      const body = p.lines.map((ln) => ln.map((w) => w.text).join(' ')).join('\n');
      return `${i + 1}\n${formatSrtTimestamp(p.startMs)} --> ${formatSrtTimestamp(p.endMs)}\n${body}\n`;
    })
    .join('\n');
}

/** Export caption pages faithfully to WebVTT. */
export function exportPagesToVtt(pages: CaptionPage[]): string {
  const cues = pages
    .map((p) => {
      const body = p.lines.map((ln) => ln.map((w) => w.text).join(' ')).join('\n');
      return `${formatVttTimestamp(p.startMs)} --> ${formatVttTimestamp(p.endMs)}\n${body}\n`;
    })
    .join('\n');
  return `WEBVTT\n\n${cues}`;
}
