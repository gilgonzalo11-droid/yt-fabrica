export type Tech =
  | 'camera'
  | 'parallax'
  | 'zoomPunch'
  | 'kinetic'
  | 'frame'
  | 'transition'
  | 'speedRamp';

export type CameraMove = 'pushIn' | 'pullOut' | 'panL' | 'panR' | 'handheld';
export type FrameStyle = 'polaroid' | 'window' | 'screen';
export type TransitionStyle = 'whipPan' | 'circleMask';
export type SfxKind = 'whoosh' | 'riser' | 'hit';

export interface SubtitleCue {
  from: number;
  durationInFrames: number;
  texto: string;
}

export interface SceneSpec {
  id: string;
  src: string; // ruta dentro de remotion/public (png/jpg/mp4)
  kind: 'image' | 'video' | 'quote';
  start: number; // segundos
  dur: number; // segundos
  offset?: number; // segundos dentro del clip (videos)
  audio?: string; // audio opcional por escena
  techniques: Tech[];
  camera?: CameraMove;
  layers?: string[]; // PNGs [fondo, sujeto, primer plano] => parallax real
  keyword?: string; // 3-5 palabras máx
  punchAt?: number[]; // seg relativos a la escena
  frameStyle?: FrameStyle;
  transitionOut?: TransitionStyle;
  ramp?: { rate: number };
  silenceBefore?: number; // seg de silencio de música antes del punch
  sfx?: SfxKind[];
  quoteText?: string;
  quoteAuthor?: string;
}

export interface EditPlan {
  fps: number;
  title?: string;
  subtitle?: string;
  scenes: SceneSpec[];
  voiceSrc?: string;
  musicSrc?: string;
  subtitles?: SubtitleCue[];
}
