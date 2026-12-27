import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import {
  CHARACTER_META,
  SceneArtContext,
  fitFontSize,
  DarkGridCanvas,
  SafeAreaFrame,
  asNodes,
  clampStr,
  deriveClausesFromSpoken,
  safeText,
} from '../components/motion/shared';
import type { MotionSceneProps } from '../components/motion/shared';
import { VoiceReactiveWave } from '../components/VoiceReactiveWave';
import { CameraMotionRig, ParallaxDepthLayer, SubtleParticlesLayer, type CameraMotionMode } from './animations';
import {
  AscendingCounter,
  CauseConsequenceMap,
  CountdownTimerGraphic,
  DecisionTreeGraphic,
  DrawnUnderline,
  HandDrawnCircle,
  HorizontalTimeline,
  MarkerHighlighter,
  SimpleBarChart,
  TwoWayComparison,
} from './Infographics';
import {
  DirectionalLetterReveal,
  FullscreenImpactWord,
  GiantHeroWord,
  KineticQuoteBlock,
  MaskedTextReveal,
  MorphingHeadline,
  ProgressivePhraseBlocks,
  SplitScaleHeadline,
} from './KineticTypography';
import { REINICIA_BRAND_PALETTE, resolveFontFamily } from './presets';
import type { SceneTemplateName } from './types';

const resolveImg = (src?: string): string => {
  if (!src) return '';
  if (/^https?:\/\//i.test(src) || src.startsWith('/') || src.startsWith('data:')) return src;
  return staticFile(src);
};

const VALID_CAM_MODES = new Set<CameraMotionMode>([
  'static',
  'push_in',
  'pull_out',
  'pan_left',
  'pan_right',
  'zoom_pulse',
  'handheld_subtle',
]);

const resolveCamMode = (
  props: Record<string, unknown> | undefined,
  fallback: CameraMotionMode
): CameraMotionMode => {
  if (String(props?.visualIntensity ?? '').toLowerCase() === 'static') return 'static';
  const raw = String(props?.cameraMotion ?? '').trim().toLowerCase() as CameraMotionMode;
  return VALID_CAM_MODES.has(raw) ? raw : fallback;
};

const resolveDisplayFontFromProps = (
  props: Record<string, unknown> | undefined,
  fallbackKey: string
): string => {
  const ts = props?.typographyStyle as { display_font?: string } | undefined;
  return resolveFontFamily(ts?.display_font || fallbackKey);
};

const SceneBadge: React.FC<{ label: string; color: string }> = ({ label, color }) => {
  const art = React.useContext(SceneArtContext);
  const isLight = Boolean(art.isLight);
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 8,
        padding: '6px 16px',
        borderRadius: 999,
        background: isLight ? 'rgba(24, 32, 44, 0.08)' : 'rgba(13, 19, 29, 0.88)',
        border: `1.5px solid ${color}88`,
        fontFamily: resolveFontFamily('jetbrains_mono'),
        fontSize: 16,
        fontWeight: 700,
        letterSpacing: '0.14em',
        color: isLight ? art.text ?? '#18202C' : color,
        textTransform: 'uppercase',
      }}
    >
      ● {label}
    </div>
  );
};

/** 1. SceneNarrative — Storytelling scene with camera motion & optional explicit editorial title. */
export const SceneNarrative: React.FC<MotionSceneProps> = ({ themeColor, title, props }) => {
  const p = props || {};
  const headline = safeText(title || p.title, 64);
  const art = React.useContext(SceneArtContext);
  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const subInk = art.muted ?? (isLight ? '#475569' : '#CBD5E1');
  const displayFont = art.displayFont ?? resolveFontFamily('space_grotesk');
  const bodyFont = art.bodyFont ?? resolveFontFamily('inter');
  const eyebrow = safeText(p.badge ?? p.eyebrow ?? p.statusLabel, 38);
  const imgSrc = typeof p.imageSrc === 'string' ? p.imageSrc : '';
  const fallbackClauses = !imgSrc && !headline && !p.explicitSubtext ? deriveClausesFromSpoken(p, title, 2, 76) : [];
  const effectiveHeadline = headline || safeText(fallbackClauses[0], 64);
  const spoken = safeText(p.explicitSubtext ?? (!imgSrc ? fallbackClauses[1] : ''), 160);
  const camMode = p.directed ? 'static' : resolveCamMode(p, 'push_in');
  const camIntensity = camMode === 'static' ? 0 : 0.75;
  const pauseFrames = Math.min(15, Math.max(0, Number(p.visualPauseFrames || 0)));
  return (
    <DarkGridCanvas accent={themeColor}>
      <CameraMotionRig mode={camMode} intensity={camIntensity}>
        {imgSrc ? (
          <Img src={resolveImg(imgSrc)} style={{ width: '100%', height: '100%', objectFit: 'cover', opacity: effectiveHeadline || spoken ? 0.52 : 0.92 }} />
        ) : null}
      </CameraMotionRig>
      {imgSrc && (effectiveHeadline || spoken) ? (
        <AbsoluteFill style={{ background: 'linear-gradient(180deg, rgba(7,10,15,0.45) 0%, rgba(7,10,15,0.82) 100%)' }} />
      ) : null}
      {effectiveHeadline || spoken ? (
        <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'flex-start', gap: 20 }}>
          {eyebrow ? <SceneBadge label={eyebrow} color={themeColor} /> : null}
          {effectiveHeadline ? (
            <>
              <MaskedTextReveal
                text={effectiveHeadline}
                accentColor={themeColor}
                fontFamily={displayFont}
                fontSize={fitFontSize(effectiveHeadline, 70, 1480, 3, 28, displayFont)}
                delayFrames={Math.round(pauseFrames * 0.4)}
              />
              <DrawnUnderline width={420} color={themeColor} delayFrames={4 + Math.round(pauseFrames * 0.4)} />
            </>
          ) : null}
          {spoken ? (
            <div style={{ fontFamily: bodyFont, overflowWrap: 'anywhere', fontSize: fitFontSize(spoken, effectiveHeadline ? 30 : 54, 1180, effectiveHeadline ? 4 : 6, 22, bodyFont), color: imgSrc ? '#CBD5E1' : subInk, maxWidth: 1180, lineHeight: 1.38 }}>
              {spoken}
            </div>
          ) : null}
        </SafeAreaFrame>
      ) : null}
    </DarkGridCanvas>
  );
};

/** 2. SceneCharacterDialogue — Canonical Trio dialogue presentation with voice waveform & character palette. */
export const SceneCharacterDialogue: React.FC<MotionSceneProps> = ({ character, themeColor, props }) => {
  const p = props || {};
  const art = React.useContext(SceneArtContext);
  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#FFFFFF');
  const surface = art.surface ?? (isLight ? '#FFFFFF' : '#0D131D');
  const meta = CHARACTER_META[character] || CHARACTER_META.EL_HOY;
  const col = meta.color || themeColor;
  const roleDesc = meta.role;
  const imgSrc = typeof p.imageSrc === 'string' ? p.imageSrc : '';
  const line = safeText(p.dialogue ?? p.spokenText, 180);
  return (
    <DarkGridCanvas accent={col}>
      <SafeAreaFrame style={{ display: 'flex', alignItems: 'center', gap: 46 }}>
        <div
          style={{
            width: 440,
            height: 440,
            borderRadius: art.cardRadius ?? 24,
            overflow: 'hidden',
            border: `3px solid ${col}`,
            background: surface,
            boxShadow: isLight ? '0 16px 36px rgba(15,23,42,0.12)' : `0 24px 60px ${col}2A`,
            flexShrink: 0,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          {imgSrc ? (
            <Img src={resolveImg(imgSrc)} style={{ width: '100%', height: '100%', objectFit: 'cover' }} />
          ) : (
            <div style={{ textAlign: 'center', padding: 28 }}>
              <div style={{ fontFamily: resolveFontFamily('anton'), fontSize: 64, color: col }}>{meta.name}</div>
              <div style={{ fontFamily: resolveFontFamily('inter'), fontSize: 22, color: art.muted ?? '#94A3B8', marginTop: 8 }}>{roleDesc}</div>
            </div>
          )}
        </div>
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 18 }}>
          <SceneBadge label={`${meta.name} · ${roleDesc}`} color={col} />
          <div style={{ fontFamily: resolveFontFamily('poppins'), fontSize: fitFontSize(line, 42, 1000, 6, 20, resolveFontFamily('poppins')), overflowWrap: 'anywhere', fontWeight: 700, color: ink, lineHeight: 1.28 }}>
            “{line}”
          </div>
          <div style={{ marginTop: 6 }}>
            <VoiceReactiveWave color={col} bars={22} height={44} barWidth={6} gap={5} label="VOZ EN VIVO" />
          </div>
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};

/** 3. SceneComparison — Side-by-side structured comparison driven by real narrative points. */
export const SceneComparison: React.FC<MotionSceneProps> = ({ character, themeColor, title, props }) => {
  const p = props || {};
  const art = React.useContext(SceneArtContext);
  const ink = art.text ?? (art.isLight ? '#18202C' : '#FFFFFF');
  const displayFont = art.displayFont ?? resolveFontFamily('space_grotesk');
  const clauses = deriveClausesFromSpoken(p, title, 4, 78);
  const nodes = asNodes(p, []);

  const rawLeft = Array.isArray(p.leftItems) && (p.leftItems as unknown[]).length > 0
    ? p.leftItems
    : Array.isArray(p.leftPoints)
    ? p.leftPoints
    : null;
  const rawRight = Array.isArray(p.rightItems) && (p.rightItems as unknown[]).length > 0
    ? p.rightItems
    : Array.isArray(p.rightPoints)
    ? p.rightPoints
    : null;

  const leftPoints = rawLeft
    ? (rawLeft as unknown[]).map((s) => safeText(s, 78)).filter(Boolean)
    : p.directed
    ? []
    : [safeText(nodes[0]?.sublabel ?? clauses[0], 78)].filter(Boolean);

  const rightPoints = rawRight
    ? (rawRight as unknown[]).map((s) => safeText(s, 78)).filter(Boolean)
    : p.directed
    ? []
    : [safeText(nodes[1]?.sublabel ?? clauses[1], 78)].filter(Boolean);

  const explicitHeading = safeText(title ?? p.title, 64);
  const explicitBadge = safeText(p.eyebrow ?? p.badge, 36);
  return (
    <DarkGridCanvas accent={themeColor}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 28 }}>
        {explicitHeading || explicitBadge ? (
          <div style={{ textAlign: 'center' }}>
            {explicitBadge ? <SceneBadge label={explicitBadge} color={themeColor} /> : null}
            {explicitHeading ? (
              <div style={{ fontFamily: displayFont, fontSize: fitFontSize(explicitHeading, 52, 1320, 2, 32), fontWeight: 800, color: ink, marginTop: 12 }}>
                {explicitHeading}
              </div>
            ) : null}
          </div>
        ) : null}
        <TwoWayComparison
          leftTag={safeText(p.leftTag, 24, p.directed ? '' : 'LADO A')}
          leftTitle={safeText(p.leftTitle ?? nodes[0]?.label ?? clauses[0], 38, 'Perspectiva A')}
          leftPoints={leftPoints}
          leftColor={p.directed ? CHARACTER_META[p.compareCharacter as keyof typeof CHARACTER_META]?.color ?? themeColor : REINICIA_BRAND_PALETTE.EL_AHORA}
          leftImage={typeof p.compareImageSrc === 'string' ? resolveImg(p.compareImageSrc) : undefined}
          rightTag={safeText(p.rightTag, 24, p.directed ? '' : 'LADO B')}
          rightTitle={safeText(p.rightTitle ?? nodes[1]?.label ?? clauses[1], 38, 'Perspectiva B')}
          rightPoints={rightPoints}
          rightColor={p.directed && p.compareCharacter ? CHARACTER_META[character].color : themeColor}
          rightImage={typeof p.compareImageSrc === 'string' && typeof p.imageSrc === 'string' ? resolveImg(p.imageSrc) : undefined}
        />
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};

/** 4. SceneMetaphor — Visual reframing metaphor morphing a contrast into narrative clarity. */
export const SceneMetaphor: React.FC<MotionSceneProps> = ({ themeColor, title, props }) => {
  const p = props || {};
  const clauses = deriveClausesFromSpoken(p, title, 3, 74);
  const rawNodes = asNodes(p, []);
  const nodes =
    rawNodes.length >= 2
      ? rawNodes.slice(0, 3)
      : clauses.map((cl, idx) => ({
          step: idx + 1,
          label: safeText(cl, 34),
          sublabel: cl.length > 34 ? safeText(cl, 74) : '',
        }));
  const explicitBadge = safeText(p.eyebrow ?? p.badge, 36);
  return (
    <DarkGridCanvas accent={themeColor}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 32 }}>
        {explicitBadge ? <SceneBadge label={explicitBadge} color={themeColor} /> : null}
        <MorphingHeadline
          beforeText={safeText(p.beforeText ?? p.myth ?? clauses[0], 44)}
          afterText={safeText(p.afterText ?? title ?? p.truth ?? clauses[1], 44)}
          accentColor={themeColor}
        />
        {nodes.length > 0 ? (
          <CauseConsequenceMap
            accentColor={themeColor}
            nodes={nodes.slice(0, 3).map((n, i) => ({
              tag: `FASE 0${i + 1}`,
              title: safeText(n.label, 34, `Fase ${i + 1}`),
              detail: safeText(n.sublabel, 74),
              color: i === 0 ? REINICIA_BRAND_PALETTE.EL_AHORA : i === 1 ? REINICIA_BRAND_PALETTE.EL_MANANA : themeColor,
            }))}
          />
        ) : null}
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};

/** 5. SceneImpact — High-contrast full-screen punchline ONLY when an explicit visual title is provided. */
export const SceneImpact: React.FC<MotionSceneProps> = ({ themeColor, title, props }) => {
  const p = props || {};
  const word = safeText(p.impactWord ?? title ?? p.title, 38);
  const eyebrow = safeText(p.eyebrow ?? p.badge, 40);
  const camMode = resolveCamMode(p, 'zoom_pulse');
  const intensityStr = String(p.visualIntensity ?? 'high').toLowerCase();
  const allowShake = intensityStr === 'high' || intensityStr === 'peak';
  return (
    <AbsoluteFill style={{ overflow: 'hidden' }}>
      <CameraMotionRig
        mode={camMode}
        intensity={camMode === 'static' ? 0 : 0.9}
        shakeAtFrame={allowShake ? 2 : undefined}
        shakeDuration={8}
      >
        <DarkGridCanvas accent={themeColor}>
          <SubtleParticlesLayer color={themeColor} count={12} opacity={0.26} />
          {word ? <FullscreenImpactWord word={word} eyebrow={eyebrow} accentColor={themeColor} /> : null}
        </DarkGridCanvas>
      </CameraMotionRig>
    </AbsoluteFill>
  );
};

/** 6. SceneKineticTitle — Mixed-scale kinetic title ONLY when explicit visual title is provided. */
export const SceneKineticTitle: React.FC<MotionSceneProps> = ({ themeColor, title, props }) => {
  const p = props || {};
  const hero = safeText(p.centerWord ?? title ?? p.title, 38);
  const eyebrow = safeText(p.eyebrow, 32);
  return (
    <DarkGridCanvas accent={themeColor}>
      <ParallaxDepthLayer depth={0.35}>
        <SubtleParticlesLayer color={themeColor} count={10} opacity={0.2} />
      </ParallaxDepthLayer>
      {hero ? (
        <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 22 }}>
          {eyebrow ? (
            <DirectionalLetterReveal
              text={eyebrow}
              accentColor={themeColor}
              fontSize={42}
              highlightIndices={[0, 1]}
            />
          ) : null}
          <SplitScaleHeadline
            leftSmall={safeText(p.leftSmall, 18)}
            centerGiant={hero}
            rightSmall={safeText(p.rightSmall, 18)}
            supportLine={safeText(p.subtitle ?? p.subtext, 92)}
            accentColor={themeColor}
            delayFrames={8}
          />
          <DrawnUnderline width={500} color={themeColor} delayFrames={14} />
        </SafeAreaFrame>
      ) : null}
    </DarkGridCanvas>
  );
};

/** 7. SceneInfographic — Honest data-driven or conceptual comparison graphic (zero invented stats). */
export const SceneInfographic: React.FC<MotionSceneProps> = ({ themeColor, title, props }) => {
  const p = props || {};
  const clauses = deriveClausesFromSpoken(p, title, 3, 44);
  const nodes = asNodes(p, []);
  const hasExplicitBars = Array.isArray(p.bars) && (p.bars as unknown[]).length > 0;
  const isVerified = String(p.dataMode || '').toLowerCase() === 'verified_script' && hasExplicitBars;

  const rawBars: Array<{ label: string; value: number; unit?: string; color?: string }> = hasExplicitBars
    ? (p.bars as Array<{ label: string; value: number; unit?: string; color?: string }>)
    : (nodes.length >= 2
        ? nodes.slice(0, 3).map((n) => safeText(n.label, 38))
        : clauses.length >= 2
        ? clauses.slice(0, 3)
        : [safeText(title ?? p.title, 38, 'Factor principal'), 'Impacto relativo']
      ).map((lbl, idx) => ({
        label: lbl,
        value: idx === 0 ? 78 : idx === 1 ? 52 : 66,
        unit: '',
        color: idx === 0 ? REINICIA_BRAND_PALETTE.EL_AHORA : idx === 1 ? themeColor : REINICIA_BRAND_PALETTE.EL_MANANA,
      }));

  const hasExplicitMetrics =
    typeof p.metric1 === 'number' && typeof p.metric2 === 'number' && typeof p.metric3 === 'number';

  return (
    <DarkGridCanvas accent={themeColor}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 22 }}>
        <div style={{ display: 'flex', width: '100%', maxWidth: 1440, justifyContent: 'space-between', alignItems: 'center' }}>
          <SceneBadge label={isVerified ? 'DATO DEL GUION' : 'ESQUEMA CONCEPTUAL'} color={themeColor} />
          <div style={{ fontFamily: resolveFontFamily('inter'), fontSize: 22, color: '#CBD5E1' }}>
            <MarkerHighlighter
              text={safeText(p.highlightTag, 34, isVerified ? 'DATOS VERIFICADOS' : 'ESCALA ILUSTRATIVA')}
              color={themeColor}
            />
          </div>
        </div>
        <SimpleBarChart
          title={safeText(title ?? p.title ?? clauses[0], 56, 'COMPARATIVA VISUAL')}
          bars={rawBars}
          sourceLabel={safeText(
            p.sourceLabel,
            72,
            isVerified ? 'Cifras tomadas del guion' : 'Escala conceptual sin cifras inventadas'
          )}
          accentColor={themeColor}
        />
        {hasExplicitMetrics ? (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 20, width: '100%', maxWidth: 1440 }}>
            <AscendingCounter target={Number(p.metric1)} suffix={String(p.metric1Suffix || '')} label={safeText(p.metric1Label, 34, 'Indicador 1')} color={themeColor} />
            <AscendingCounter target={Number(p.metric2)} suffix={String(p.metric2Suffix || '')} label={safeText(p.metric2Label, 34, 'Indicador 2')} color={REINICIA_BRAND_PALETTE.EL_AHORA} />
            <AscendingCounter target={Number(p.metric3)} suffix={String(p.metric3Suffix || '')} label={safeText(p.metric3Label, 34, 'Indicador 3')} color={REINICIA_BRAND_PALETTE.EL_MANANA} />
          </div>
        ) : null}
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};

/** 8. SceneTimeline — Progressive narrative timeline derived directly from scene steps or narration. */
export const SceneTimeline: React.FC<MotionSceneProps> = ({ themeColor, title, props }) => {
  const p = props || {};
  const art = React.useContext(SceneArtContext);
  const ink = art.text ?? (art.isLight ? '#18202C' : '#FFFFFF');
  const displayFont = art.displayFont ?? resolveFontFamily('space_grotesk');
  const clauses = deriveClausesFromSpoken(p, title, 4, 72);
  const rawNodes = asNodes(p, []);
  const nodes =
    rawNodes.length >= 2
      ? rawNodes.slice(0, 4)
      : clauses.map((cl, idx) => ({
          step: idx + 1,
          label: safeText(cl, 32),
          sublabel: cl.length > 32 ? safeText(cl, 72) : '',
        }));
  const safeNodes = nodes.length > 0 ? nodes : [{ step: 1, label: safeText(title ?? p.title, 32, 'Inicio'), sublabel: '' }];
  const explicitHeading = safeText(title ?? p.title, 56);
  const explicitBadge = safeText(p.eyebrow ?? p.badge, 36);
  return (
    <DarkGridCanvas accent={themeColor}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 36 }}>
        {explicitHeading || explicitBadge ? (
          <div style={{ textAlign: 'center' }}>
            {explicitBadge ? <SceneBadge label={explicitBadge} color={themeColor} /> : null}
            {explicitHeading ? (
              <div style={{ fontFamily: displayFont, fontSize: fitFontSize(explicitHeading, 52, 1320, 2, 32), fontWeight: 800, color: ink, marginTop: 12 }}>
                {explicitHeading}
              </div>
            ) : null}
          </div>
        ) : null}
        <HorizontalTimeline
          accentColor={themeColor}
          steps={safeNodes.slice(0, 4).map((n, i) => ({
            time: `ETAPA 0${i + 1}`,
            title: safeText(n.label, 34, `Etapa ${i + 1}`),
            detail: safeText(n.sublabel, 74),
          }))}
        />
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};

/** 9. SceneBeforeAfter — Clear visual Before vs After transformation driven by narrative props. */
export const SceneBeforeAfter: React.FC<MotionSceneProps> = ({ themeColor, title, props }) => {
  const p = props || {};
  const art = React.useContext(SceneArtContext);
  const ink = art.text ?? (art.isLight ? '#18202C' : '#FFFFFF');
  const displayFont = art.displayFont ?? resolveFontFamily('space_grotesk');
  const clauses = deriveClausesFromSpoken(p, title, 4, 78);
  const nodes = asNodes(p, []);
  const explicitHeading = safeText(title ?? p.title, 56);
  const explicitBadge = safeText(p.eyebrow ?? p.badge, 36);
  const beforePoints = Array.isArray(p.beforePoints)
    ? (p.beforePoints as string[]).map((s) => safeText(s, 78)).filter(Boolean)
    : [safeText(nodes[0]?.sublabel ?? clauses[0], 78)].filter(Boolean);
  const afterPoints = Array.isArray(p.afterPoints)
    ? (p.afterPoints as string[]).map((s) => safeText(s, 78)).filter(Boolean)
    : [safeText(nodes[1]?.sublabel ?? clauses[1], 78)].filter(Boolean);
  return (
    <DarkGridCanvas accent={themeColor}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 26 }}>
        {explicitBadge ? <SceneBadge label={explicitBadge} color={themeColor} /> : null}
        {explicitHeading ? (
          <div style={{ fontFamily: displayFont, fontSize: fitFontSize(explicitHeading, 50, 1320, 2, 32), fontWeight: 800, color: ink }}>
            {explicitHeading}
          </div>
        ) : null}
        <TwoWayComparison
          leftTag={safeText(p.beforeTag, 20, 'ANTES')}
          leftTitle={safeText(p.beforeTitle ?? nodes[0]?.label ?? clauses[0], 36, 'Estado previo')}
          leftPoints={beforePoints}
          leftColor={REINICIA_BRAND_PALETTE.alert}
          rightTag={safeText(p.afterTag, 20, 'DESPUÉS')}
          rightTitle={safeText(p.afterTitle ?? nodes[1]?.label ?? clauses[1], 36, 'Estado posterior')}
          rightPoints={afterPoints}
          rightColor={themeColor}
        />
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};

/** 10. SceneQuote — Editorial documentary quote presentation derived from narration or explicit quote. */
export const SceneQuote: React.FC<MotionSceneProps> = ({ themeColor, title, props }) => {
  const p = props || {};
  const quoteText = safeText(p.quote ?? p.spokenText ?? title, 180, 'Reflexión clave');
  return (
    <DarkGridCanvas accent={themeColor}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 26 }}>
        <SceneBadge label={safeText(p.badge ?? p.eyebrow, 28, 'IDEA CENTRAL')} color={themeColor} />
        <KineticQuoteBlock
          quote={quoteText}
          author={safeText(p.author, 44, '')}
          accentColor={themeColor}
        />
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};

/** 11. SceneExplanation — Progressive multi-block explanation with decision fork or optional timer. */
export const SceneExplanation: React.FC<MotionSceneProps> = ({ themeColor, title, props }) => {
  const p = props || {};
  const art = React.useContext(SceneArtContext);
  const ink = art.text ?? (art.isLight ? '#18202C' : '#FFFFFF');
  const clauses = deriveClausesFromSpoken(p, title, 4, 84);
  const rawNodes = asNodes(p, []);
  const nodes =
    rawNodes.length >= 2
      ? rawNodes.slice(0, 3)
      : clauses.slice(0, 3).map((cl, idx) => ({
          step: idx + 1,
          label: safeText(cl, 34),
          sublabel: cl.length > 34 ? safeText(cl, 84) : '',
        }));

  const showTimer = Boolean(p.showTimer && Number(p.secondsTotal) > 0);
  const rootQuestion = safeText(p.rootQuestion ?? title ?? clauses[0], 68, '¿Cuál es el punto de giro?');
  const rawLeft = (p.leftBranch && typeof p.leftBranch === 'object' ? p.leftBranch : {}) as {
    condition?: string;
    outcome?: string;
  };
  const rawRight = (p.rightBranch && typeof p.rightBranch === 'object' ? p.rightBranch : {}) as {
    condition?: string;
    outcome?: string;
  };
  const displayFont = art.displayFont ?? resolveDisplayFontFromProps(p, 'space_grotesk');
  const explicitBadge = safeText(p.eyebrow ?? p.badge, 36);
  const explicitHeading = safeText(title ?? p.title, 56);
  return (
    <DarkGridCanvas accent={themeColor}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 22 }}>
        {explicitBadge ? <SceneBadge label={explicitBadge} color={themeColor} /> : null}
        {explicitHeading ? (
          <div style={{ fontFamily: displayFont, fontSize: fitFontSize(explicitHeading, 48, 1320, 2, 30), fontWeight: 800, color: ink, textAlign: 'center' }}>
            {explicitHeading}
          </div>
        ) : null}
        {showTimer ? (
          <CountdownTimerGraphic
            secondsTotal={Math.max(10, Number(p.secondsTotal) || 60)}
            label={safeText(p.timerLabel ?? clauses[0], 56, 'Cuenta regresiva')}
            accentColor={themeColor}
          />
        ) : (
          <DecisionTreeGraphic
            rootQuestion={rootQuestion}
            leftBranch={{
              condition: safeText(rawLeft.condition, 24, 'OPCIÓN A'),
              outcome: safeText(rawLeft.outcome ?? nodes[0]?.sublabel ?? clauses[0], 80, 'Consecuencia A'),
              color: REINICIA_BRAND_PALETTE.EL_AHORA,
            }}
            rightBranch={{
              condition: safeText(rawRight.condition, 24, 'OPCIÓN B'),
              outcome: safeText(rawRight.outcome ?? nodes[1]?.sublabel ?? clauses[1], 80, 'Consecuencia B'),
              color: themeColor,
            }}
          />
        )}
        {nodes.length > 0 ? (
          <ProgressivePhraseBlocks
            accentColor={themeColor}
            blocks={nodes.slice(0, 2).map((n, i) => ({
              label: `CLAVE 0${i + 1}`,
              text: n.sublabel && n.sublabel !== n.label ? `${n.label}: ${n.sublabel}` : n.label,
              emphasize: i === 1,
            }))}
          />
        ) : null}
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};

/** 12. SceneResolution — Clean high-contrast closing resolution & explicit action takeaway. */
export const SceneResolution: React.FC<MotionSceneProps> = ({ themeColor, title, props }) => {
  const p = props || {};
  const art = React.useContext(SceneArtContext);
  const ink = art.text ?? (art.isLight ? '#18202C' : '#F1F5F9');
  const muted = art.muted ?? (art.isLight ? '#475569' : '#E2E8F0');
  const badge = safeText(p.eyebrow ?? p.badge, 36);
  const heroWord = safeText(p.heroWord ?? title, 64);
  const customTakeaway = safeText(p.takeaway ?? p.spokenText, 140);
  const rawActionHighlight = safeText(p.actionHighlight, 36);
  const normHero = heroWord.toLowerCase().replace(/\s+/g, ' ').trim();
  const normAction = rawActionHighlight.toLowerCase().replace(/\s+/g, ' ').trim();
  const actionHighlight =
    rawActionHighlight && normAction && !normHero.includes(normAction) ? rawActionHighlight : '';
  const displayFont = art.displayFont ?? resolveDisplayFontFromProps(p, 'space_grotesk');
  return (
    <DarkGridCanvas accent={themeColor}>
      <SubtleParticlesLayer color={themeColor} count={10} opacity={0.22} />
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 26, textAlign: 'center' }}>
        {badge ? <SceneBadge label={badge} color={themeColor} /> : null}
        {heroWord ? <GiantHeroWord word={heroWord} accentColor={themeColor} fontSize={fitFontSize(heroWord, 92, 1440, 2, 48)} /> : null}
        {customTakeaway ? (
          <div style={{ fontFamily: displayFont, fontSize: 38, fontWeight: 700, color: ink, maxWidth: 1180, lineHeight: 1.32 }}>
            {actionHighlight ? (
              <HandDrawnCircle color={themeColor}>
                <span style={{ display: 'inline-block', padding: '2px 22px' }}>{actionHighlight}</span>
              </HandDrawnCircle>
            ) : null}
            <div style={{ fontFamily: resolveFontFamily('inter'), fontSize: 30, fontWeight: 600, color: muted, marginTop: actionHighlight ? 18 : 0 }}>
              {customTakeaway}
            </div>
          </div>
        ) : null}
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};

export const SCENE_TEMPLATE_COMPONENTS: Record<SceneTemplateName, React.FC<MotionSceneProps>> = {
  SceneNarrative,
  SceneCharacterDialogue,
  SceneComparison,
  SceneMetaphor,
  SceneImpact,
  SceneKineticTitle,
  SceneInfographic,
  SceneTimeline,
  SceneBeforeAfter,
  SceneQuote,
  SceneExplanation,
  SceneResolution,
};
