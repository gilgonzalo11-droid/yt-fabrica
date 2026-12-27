import React, {useEffect, useState} from 'react';
import {continueRender, delayRender, useCurrentFrame, useVideoConfig} from 'remotion';

// Optional inspection only. Browser layout measurements do not imply semantic vision.
export const QAGeometry: React.FC = () => {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  const [handle] = useState(() => delayRender('QA measured glyph capture'));
  useEffect(() => {
    let cancelled = false;
    document.fonts.ready.then(() => requestAnimationFrame(() => {
      if (cancelled) return;
      const texts: Record<string, unknown>[] = [];
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      let node: Node | null;
      while ((node = walker.nextNode())) {
        const el = node.parentElement;
        if (!el || !node.textContent?.trim() || el.closest('script,style,[data-f13-role="decorative"]')) continue;
        let visible = true;
        for (let a: Element | null = el; a; a = a.parentElement) {
          const s = getComputedStyle(a);
          if (s.display === 'none' || s.visibility === 'hidden' || Number(s.opacity) < .05) visible = false;
        }
        if (!visible) continue;
        const range = document.createRange(); range.selectNodeContents(node);
        const r = range.getBoundingClientRect();
        if (!r.width || !r.height) continue;
        let clipped = false;
        for (let a: Element | null = el; a; a = a.parentElement) {
          const s = getComputedStyle(a), b = a.getBoundingClientRect();
          // Per-axis clipping; a scrolling text container is not necessarily cropped on both axes.
          if (['hidden','clip'].includes(s.overflowX) && (r.left < b.left-1 || r.right > b.right+1)) clipped = true;
          if (['hidden','clip'].includes(s.overflowY) && (r.top < b.top-1 || r.bottom > b.bottom+1)) clipped = true;
        }
        texts.push({text: node.textContent.trim(), rect:[r.x,r.y,r.width,r.height], clipped,
          role:el.closest('[data-f13-role="caption"]')?'caption':'composition',
          scene:el.closest('[data-f13-scene]')?.getAttribute('data-f13-scene') || null,
          fontSize:getComputedStyle(el).fontSize, color:getComputedStyle(el).color});
      }
      console.log('F13_QA_GEOMETRY:'+JSON.stringify({frame,width,height,texts}));
      continueRender(handle);
    }));
    return () => {cancelled = true;};
  }, [frame,width,height,handle]);
  return null;
};
