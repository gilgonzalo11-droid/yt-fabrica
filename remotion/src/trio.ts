import references from '../../assets/references/index.json';
import brand from '../../brand_core/personaje.json';
import editorial from '../../brand_core/trio_editorial.json';
import type { CharacterId, ThemeColor } from './types/master';

export const CHARACTER_META = Object.fromEntries(references.references.map((ref) => {
  const id = ref.role as CharacterId;
  return [id, {
    name: ref.label,
    color: editorial[id].display_hex as ThemeColor,
    subtitleColor: brand.personajes[id].color_subtitulos_hex as ThemeColor,
    role: editorial[id].narrative_role,
  }];
})) as Record<CharacterId, { name: string; color: ThemeColor; subtitleColor: ThemeColor; role: string }>;
