import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import {
  DarkGridCanvas,
  FONT_MONO,
  MaskReveal,
  SafeAreaFrame,
  SceneArtContext,
  type MotionSceneProps,
  asNodes,
  deriveClausesFromSpoken,
  fitFontSize,
  safeText,
  useThemeSpec,
} from './shared';

/**
 * Community Voice / Relatable Testimony Card:
 * Displays a viewer thought or lived-experience quote from the real narration,
 * without fabricating upvote/reply statistics unless explicitly provided.
 */
export const YoutubeCommentCard: React.FC<MotionSceneProps> = ({
  themeColor,
  title,
  props,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = useThemeSpec();
  const art = React.useContext(SceneArtContext);

  const isLight = Boolean(art.isLight);
  const ink = art.text ?? (isLight ? '#18202C' : '#F8FAFC');
  const mutedInk = art.muted ?? (isLight ? '#526071' : '#94A3B8');
  const surfaceBg = art.surface ?? (isLight ? '#FFFFFF' : '#11161F');
  const cardRadius = art.cardRadius ?? 26;

  const strictNoDemo = Boolean(props?.directed || props?.strictContent);
  const clauses = deriveClausesFromSpoken(props, title, 2, 136);
  const nodes = asNodes(props, []);
  const commentText = safeText(
    props?.commentText ?? nodes[0]?.sublabel ?? nodes[0]?.label ?? (strictNoDemo ? '' : clauses[0]) ?? title,
    180,
    ''
  );
  const hasAuthor = Boolean(String(props?.authorHandle || '').trim());
  const authorHandle = hasAuthor ? safeText(props?.authorHandle, 32) : '';
  const isDramatized = Boolean(props?.dramatized || !hasAuthor);
  const badgeText = safeText(
    props?.badge,
    36,
    isDramatized ? 'REFLEXIÓN DRAMATIZADA' : 'TESTIMONIO VERIFICADO'
  );
  const pop = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 14, stiffness: 155, mass: 0.85 } });
  const commentFont = fitFontSize(commentText, 38, 1020, 3, 24);
  const explicitLikes = typeof props?.likes === 'number' && props.likes > 0 ? Math.round(props.likes) : null;

  return (
    <DarkGridCanvas accent={themeColor} gridSize={48}>
      <SafeAreaFrame style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 26 }}>
        <MaskReveal delay={2}>
          <span
            style={{
              fontFamily: FONT_MONO,
              fontSize: 16,
              fontWeight: 800,
              letterSpacing: '0.16em',
              color: isLight ? '#B45309' : '#FFD400',
              padding: '7px 20px',
              borderRadius: 999,
              border: '1.5px solid rgba(255,212,0,0.55)',
              background: 'rgba(255,212,0,0.12)',
            }}
          >
            {badgeText}
          </span>
        </MaskReveal>

        <div
          style={{
            width: 1220,
            padding: '44px 52px',
            borderRadius: cardRadius,
            background: surfaceBg,
            border: `2px solid ${isLight ? 'rgba(24,32,44,0.14)' : 'rgba(255,255,255,0.14)'}`,
            boxShadow: isLight ? '0 22px 48px rgba(15,23,42,0.12)' : `0 32px 76px rgba(0,0,0,0.72), 0 0 36px ${themeColor}1F`,
            display: 'flex',
            gap: 30,
            alignItems: 'flex-start',
            opacity: pop,
            transform: `translateY(${((1 - pop) * 32).toFixed(1)}px) scale(${(0.93 + 0.07 * pop).toFixed(3)})`,
          }}
        >
          <div
            style={{
              width: 82,
              height: 82,
              borderRadius: 999,
              background: `linear-gradient(135deg, ${themeColor}, #9D4EDD)`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontFamily: theme.displayFont,
              fontSize: 38,
              fontWeight: 800,
              color: '#070A0F',
              flexShrink: 0,
            }}
          >
            {(authorHandle ? authorHandle.replace(/^@/, '').charAt(0).toUpperCase() : 'R') || 'R'}
          </div>

          <div style={{ flex: 1 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 14, marginBottom: 14 }}>
              <span style={{ fontSize: 22, fontWeight: 800, color: ink }}>
                {authorHandle || 'Voz interior'}
              </span>
              <span
                style={{
                  marginLeft: 'auto',
                  fontFamily: FONT_MONO,
                  fontSize: 16,
                  fontWeight: 700,
                  color: isLight ? '#0F766E' : themeColor,
                  padding: '4px 12px',
                  borderRadius: 99,
                  background: `${themeColor}1A`,
                }}
              >
                {isDramatized ? 'DRAMATIZACIÓN' : 'ACREDITADO'}
              </span>
            </div>

            <div style={{ fontSize: commentFont, fontWeight: 600, lineHeight: 1.32, color: ink, marginBottom: 22 }}>
              {commentText ? `“${commentText}”` : ''}
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: 28, fontFamily: FONT_MONO, fontSize: 18, color: mutedInk }}>
              {explicitLikes ? <span style={{ color: '#00C8A8', fontWeight: 800 }}>👍 {explicitLikes}</span> : null}
              <span style={{ color: isLight ? '#B45309' : '#FFD400', fontWeight: 700 }}>
                {isDramatized ? '● Escena dramatizada del guion' : '● Testimonio acreditado'}
              </span>
            </div>
          </div>
        </div>
      </SafeAreaFrame>
    </DarkGridCanvas>
  );
};
