"""Fábrica 13 — Semantic Art Direction Engine for YouTube Thumbnails (REINICIA).

Interprets ANY episode's theme, conflict, emotions, objects, time-of-day, and stakes
BEFORE selecting typography, materials, colors, lighting, volume/depth, conceptual FX,
composition, and scene props.

Core design principles:
1. No single formula: breaks the repetitive "dark navy + neon sparkles + chrome bevel"
   rut by adapting environment, typography personality, material, lighting, and graphic
   props to the actual semantic domain of the episode.
2. Conceptual-only effects: smoke, cracks, drips, glints, LEDs, or red-ink marks are
   activated ONLY when tied to an explicit conceptual justification; otherwise
   `particle_motif = "none"` keeps clean, high-contrast negative space.
3. Extensible & non-rigid: recognizes 7 rich semantic universes (TERROR_HALLOWEEN,
   DINERO_FINANZAS, MADRUGADA_INSOMNIO, PSICOLOGIA_PERFECCIONISMO, HABITOS_PRODUCTIVIDAD,
   CIENCIA_CURIOSIDAD, MOTIVACION_DISCIPLINA) and dynamically synthesizes a custom hybrid
   direction (`CUSTOM_SEMANTIC`) for any unforeseen topic.
4. Brand cohesion: keeps REINICIA's canonical Trio identities (El Ahora, El Mañana,
   El Hoy) recognizable while letting world, props, light, and lettering evolve.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

ENGINE_VERSION = "f13_semantic_art_director_v1"


def _fold(text: Any) -> str:
    s = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", s).strip().lower()


def _tok(text: Any) -> list[str]:
    return re.findall(r"\d+|[a-z]+", _fold(text))


# ---------------------------------------------------------------------------
# 1. Extensible Semantic Art-Direction Universes (Orientative, Non-Rigid)
# ---------------------------------------------------------------------------

SEMANTIC_UNIVERSES: dict[str, dict[str, Any]] = {
    "TERROR_HALLOWEEN": {
        "id": "TERROR_HALLOWEEN",
        "label": "Terror / Halloween / Suspenso Oscuro",
        "keywords": (
            "terror", "halloween", "miedo", "pesadilla", "fantasma", "monstruo", "bruja",
            "cementerio", "maldito", "maldicion", "sombra", "sombras", "oscuro", "oscuridad",
            "grito", "sangre", "calabaza", "espanto", "horror", "paranormal", "embrujad",
            "acecha", "observa", "susurr", "pasillo", "puerta", "silencio", "sustos",
            "sobrenatural", "espeluznante", "cadaver", "nocturn", "cripta", "niebla",
        ),
        "strong_keywords": (
            "terror", "halloween", "pesadilla", "fantasma", "monstruo", "cementerio",
            "horror", "paranormal", "calabaza", "embrujad", "maldito", "maldicion",
            "espanto", "espeluznante", "sobrenatural",
        ),
        "palette_hex": ["#0A080C", "#C91E2A", "#E6D9C3", "#E86A17"],
        "bg_rgb": (10, 8, 12),
        "accent_rgb": (204, 30, 42),
        "secondary_rgb": (230, 217, 195),
        "atmosphere_rgb": (74, 88, 84),
        "scene_world": "haunted_mist_corridor",
        "scene_props": ["niebla baja orgánica", "sombras alargadas inquietantes", "umbral/puerta entreabierta", "luz lunar fría / linterna cálida"],
        "lighting_summary": "Luz lunar espectral fría desde atrás con contraluz carmesí/ámbar tenebroso desde abajo; sombras profundas.",
        "slot_directions": {
            "M1": {
                "style_profile": "HORROR_MISTERIO",
                "font_family": "editorial_serif",
                "font_complement": "scratch_hand",
                "letter_form": "serif irregular agrietado con bordes desgastados y goteo sutil",
                "material": "haunted_cracked_bone",
                "gradient_stops": [(244, 234, 214), (206, 178, 152), (124, 24, 32)],
                "extrusion_near": (78, 12, 20),
                "extrusion_far": (14, 4, 8),
                "extrusion_depth": 14,
                "extrusion_vec": (0.22, 0.97),
                "bevel_strength": 2.8,
                "shininess": 18.0,
                "rim_glow_rgb": (212, 34, 46),
                "bounce_rgb": (184, 32, 38),
                "bounce_from": "bottom",
                "tilt_deg": -2.2,
                "perspective_skew": 0.04,
                "stroke_rgb": (12, 4, 8),
                "stroke_width": 6,
                "effects": ["extrusion_3d", "bevel_relief", "cracks", "edge_roughen", "melt_drips", "multilayer_shadow"],
                "particle_motif": "haunted_mist",
                "effects_reason": "Humo rasante, grietas y goteo sutil refuerzan el suspenso físico y lo inquietante del relato de terror.",
            },
            "M2": {
                "style_profile": "HORROR_MISTERIO",
                "font_family": "editorial_serif",
                "font_complement": "precision_tech",
                "letter_form": "oposición entre serif carcomido carmesí a la izquierda y hueso/luna contenido a la derecha",
                "material": "cracked_obsidian",
                "right_material": "weathered_stone",
                "gradient_stops": [(255, 220, 198), (222, 42, 48), (94, 10, 20)],
                "right_gradient_stops": [(244, 248, 246), (178, 208, 204), (88, 118, 118)],
                "extrusion_near": (74, 10, 18),
                "extrusion_far": (12, 3, 6),
                "extrusion_depth": 14,
                "extrusion_vec": (-0.28, 0.96),
                "bevel_strength": 2.6,
                "shininess": 20.0,
                "rim_glow_rgb": (224, 52, 44),
                "right_rim_rgb": (162, 212, 206),
                "bounce_rgb": (196, 48, 32),
                "bounce_from": "bottom",
                "tilt_deg": 1.8,
                "perspective_skew": 0.02,
                "stroke_rgb": (12, 4, 8),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "bevel_relief", "cracks", "edge_roughen", "multilayer_shadow"],
                "particle_motif": "haunted_mist",
                "effects_reason": "Contraste entre amenaza carmesí erosionada y calma lunar pálida sin chispas digitales ajenas al género.",
            },
            "M3": {
                "style_profile": "HORROR_MISTERIO",
                "font_family": "scratch_hand",
                "font_complement": "editorial_serif",
                "letter_form": "trazo irregular rasgado con eco espectral tenue en la penumbra",
                "material": "haunted_cracked_bone",
                "gradient_stops": [(250, 242, 226), (226, 134, 62), (146, 28, 24)],
                "extrusion_near": (66, 18, 16),
                "extrusion_far": (14, 5, 8),
                "extrusion_depth": 10,
                "extrusion_vec": (0.20, 0.96),
                "bevel_strength": 2.2,
                "shininess": 16.0,
                "rim_glow_rgb": (236, 106, 28),
                "bounce_rgb": (214, 54, 34),
                "bounce_from": "right",
                "tilt_deg": -1.5,
                "perspective_skew": 0.02,
                "stroke_rgb": (10, 4, 6),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "edge_roughen", "cracks", "ghost_echo", "multilayer_shadow"],
                "particle_motif": "haunted_mist",
                "effects_reason": "Eco fantasma y trazo rasgado evocan presencia invisible en la oscuridad.",
            },
        },
    },
    "DINERO_FINANZAS": {
        "id": "DINERO_FINANZAS",
        "label": "Dinero / Finanzas / Costo Real",
        "keywords": (
            "dinero", "plata", "finanzas", "gasta", "gastas", "gasto", "compra", "compras",
            "billetera", "tarjeta", "factura", "deuda", "precio", "caro", "barato", "recibo",
            "ticket", "carrito", "tienda", "clic", "clics", "ahorro", "inversion", "sueldo",
            "banco", "credito", "cuotas", "consumo", "impulsiv", "billete", "moneda", "oro",
            "economi", "pobreza", "riqueza", "presupuesto", "pagas", "pagando", "pago",
        ),
        "strong_keywords": (
            "dinero", "plata", "finanzas", "billetera", "tarjeta", "factura", "deuda",
            "compras", "carrito", "sueldo", "credito", "ahorro", "inversion", "billete", "gastas",
        ),
        "palette_hex": ["#071410", "#E6B422", "#F4EFE2", "#D9383A"],
        "bg_rgb": (7, 20, 16),
        "accent_rgb": (230, 180, 34),
        "secondary_rgb": (244, 239, 226),
        "atmosphere_rgb": (20, 78, 58),
        "scene_world": "finance_vault_receipt",
        "scene_props": ["recibo térmico luminoso", "tarjeta de crédito", "monedas/lingote oro", "etiqueta de costo en rojo"],
        "lighting_summary": "Iluminación verde-esmeralda profunda de bóveda con luz cenital dorada de moneda y acento rojo de alerta financiera.",
        "slot_directions": {
            "M1": {
                "style_profile": "URGENCIA_ATENCION",
                "font_family": "heavy_block",
                "font_complement": "receipt_mono",
                "letter_form": "oro acuñado sólido con canto grueso metálico + complemento estilo ticket térmico",
                "material": "minted_bullion_gold",
                "gradient_stops": [(255, 248, 214), (236, 182, 46), (138, 86, 14)],
                "extrusion_near": (108, 66, 12),
                "extrusion_far": (20, 14, 4),
                "extrusion_depth": 18,
                "extrusion_vec": (0.24, 0.96),
                "bevel_strength": 3.8,
                "shininess": 56.0,
                "rim_glow_rgb": (240, 186, 48),
                "bounce_rgb": (218, 62, 58),
                "bounce_from": "bottom",
                "tilt_deg": 0.0,
                "perspective_skew": 0.03,
                "stroke_rgb": (16, 12, 6),
                "stroke_width": 6,
                "effects": ["extrusion_3d", "bevel_relief", "specular_sweep", "multilayer_shadow"],
                "particle_motif": "gold_mint_glint",
                "effects_reason": "Relieve de moneda acuñada y un único destello metálico sobrio comunican valor real y costo; cero chispas de neón.",
            },
            "M2": {
                "style_profile": "DISCIPLINA_MOTIVACION",
                "font_family": "heavy_block",
                "font_complement": "receipt_mono",
                "letter_form": "contraste nítido entre rojo déficit/ticket a la izquierda y oro/esmeralda controlado a la derecha",
                "material": "red_ink_correction",
                "right_material": "minted_bullion_gold",
                "gradient_stops": [(255, 224, 220), (232, 62, 62), (136, 18, 24)],
                "right_gradient_stops": [(255, 250, 224), (236, 188, 56), (146, 98, 18)],
                "extrusion_near": (96, 16, 22),
                "extrusion_far": (20, 6, 8),
                "extrusion_depth": 12,
                "extrusion_vec": (0.20, 0.96),
                "bevel_strength": 2.6,
                "shininess": 34.0,
                "rim_glow_rgb": (236, 68, 64),
                "right_rim_rgb": (240, 192, 58),
                "bounce_rgb": (230, 180, 34),
                "bounce_from": "bottom",
                "tilt_deg": 0.0,
                "perspective_skew": 0.0,
                "stroke_rgb": (16, 8, 10),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "bevel_relief", "multilayer_shadow"],
                "particle_motif": "none",
                "effects_reason": "Contraste financiero limpio (rojo factura vs oro control) sin partículas decorativas que ensucien la cifra.",
            },
            "M3": {
                "style_profile": "CIENCIA_CURIOSIDAD",
                "font_family": "receipt_mono",
                "font_complement": "heavy_block",
                "letter_form": "tipografía de recibo/extracto bancario en papel marfil mate + cifra dominante en rojo factura",
                "material": "matte_editorial_ink",
                "gradient_stops": [(252, 248, 238), (232, 224, 206), (176, 168, 152)],
                "extrusion_near": (58, 54, 46),
                "extrusion_far": (14, 16, 14),
                "extrusion_depth": 9,
                "extrusion_vec": (0.18, 0.96),
                "bevel_strength": 1.8,
                "shininess": 14.0,
                "rim_glow_rgb": (222, 66, 62),
                "bounce_rgb": (236, 188, 56),
                "bounce_from": "right",
                "tilt_deg": 0.0,
                "perspective_skew": 0.0,
                "stroke_rgb": (12, 16, 14),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "multilayer_shadow"],
                "particle_motif": "none",
                "effects_reason": "Estética sobria de ticket/extracto sin efectos superfluos para que el costo emocional se lea al instante.",
            },
        },
    },
    "MADRUGADA_INSOMNIO": {
        "id": "MADRUGADA_INSOMNIO",
        "label": "Madrugada / Insomnio / 3 AM vs Mañana",
        "keywords": (
            "3 am", "7 am", "madrugada", "alarma", "despertador", "almohada", "cama",
            "dormir", "sueno", "insomnio", "desvelo", "noche", "despertar", "manana",
            "medianoche", "nocturno", "euforia", "promesa", "zapatillas",
        ),
        "strong_keywords": (
            "3 am", "7 am", "madrugada", "alarma", "despertador", "almohada", "insomnio", "desvelo",
        ),
        "palette_hex": ["#060918", "#FF453A", "#7DD3FC", "#E0F2FE"],
        "bg_rgb": (6, 9, 24),
        "accent_rgb": (255, 69, 58),
        "secondary_rgb": (125, 211, 252),
        "atmosphere_rgb": (24, 38, 92),
        "scene_world": "midnight_clock_vs_dawn",
        "scene_props": ["reloj digital 03:00 LED rojo/ámbar", "habitación en penumbra azul índigo", "luz fría de persiana 07:00"],
        "lighting_summary": "Penumbra índigo de las 3 AM perforada por brillo LED rojo-ámbar de despertador frente a luz azul helada del amanecer.",
        "slot_directions": {
            "M1": {
                "style_profile": "URGENCIA_ATENCION",
                "font_family": "precision_tech",
                "font_complement": "modern_grotesk",
                "letter_form": "números luminosos estilo reloj digital LED con glow fósforo contenido",
                "material": "midnight_alarm_led",
                "gradient_stops": [(255, 232, 224), (255, 92, 68), (192, 26, 28)],
                "extrusion_near": (108, 18, 28),
                "extrusion_far": (12, 8, 28),
                "extrusion_depth": 14,
                "extrusion_vec": (0.20, 0.96),
                "bevel_strength": 2.8,
                "shininess": 42.0,
                "rim_glow_rgb": (255, 76, 58),
                "bounce_rgb": (96, 146, 255),
                "bounce_from": "bottom",
                "tilt_deg": 0.0,
                "perspective_skew": 0.02,
                "stroke_rgb": (10, 8, 22),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "bevel_relief", "scene_bounce_light", "multilayer_shadow"],
                "particle_motif": "clock_phosphor_glow",
                "effects_reason": "Luminiscencia fósforo de despertador digital a las 3 AM sobre oscuridad limpia; sin partículas aleatorias.",
            },
            "M2": {
                "style_profile": "TRISTEZA_NOSTALGIA",
                "font_family": "precision_tech",
                "font_complement": "heavy_block",
                "letter_form": "duelo horario limpio: LED ámbar-carmesí nocturno (3 AM) vs blanco hielo matutino (7 AM)",
                "material": "midnight_alarm_led",
                "right_material": "matte_editorial_ink",
                "gradient_stops": [(255, 240, 210), (255, 118, 52), (206, 38, 34)],
                "right_gradient_stops": [(248, 253, 255), (186, 226, 252), (104, 162, 210)],
                "extrusion_near": (92, 24, 22),
                "extrusion_far": (14, 10, 26),
                "extrusion_depth": 12,
                "extrusion_vec": (0.18, 0.96),
                "bevel_strength": 2.6,
                "shininess": 38.0,
                "rim_glow_rgb": (255, 104, 48),
                "right_rim_rgb": (132, 208, 255),
                "bounce_rgb": (125, 211, 252),
                "bounce_from": "bottom",
                "tilt_deg": 0.0,
                "perspective_skew": 0.0,
                "stroke_rgb": (8, 12, 26),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "bevel_relief", "multilayer_shadow"],
                "particle_motif": "none",
                "effects_reason": "El contraste cromático 3 AM cálido-eléctrico vs 7 AM frío-realista cuenta toda la historia sin ruido visual.",
            },
            "M3": {
                "style_profile": "CIENCIA_CURIOSIDAD",
                "font_family": "dramatic_serif_italic",
                "font_complement": "precision_tech",
                "letter_form": "editorial nocturno frío en cristal azulado lunar con eco tenue",
                "material": "frosted_holo_glass",
                "gradient_stops": [(244, 248, 255), (156, 184, 255), (68, 92, 188)],
                "extrusion_near": (32, 44, 116),
                "extrusion_far": (8, 10, 32),
                "extrusion_depth": 12,
                "extrusion_vec": (0.22, 0.95),
                "bevel_strength": 2.8,
                "shininess": 48.0,
                "rim_glow_rgb": (136, 166, 255),
                "bounce_rgb": (255, 118, 64),
                "bounce_from": "right",
                "tilt_deg": -1.2,
                "perspective_skew": 0.02,
                "stroke_rgb": (8, 10, 28),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "bevel_relief", "ghost_echo", "multilayer_shadow"],
                "particle_motif": "none",
                "effects_reason": "Eco sutil de vigilia nocturna con atmósfera limpia para máxima lectura en móvil.",
            },
        },
    },
    "PSICOLOGIA_PERFECCIONISMO": {
        "id": "PSICOLOGIA_PERFECCIONISMO",
        "label": "Psicología / Perfeccionismo / Conflicto Interno",
        "keywords": (
            "perfeccion", "perfeccionismo", "perfeccionista", "postergas", "postergar",
            "procrastin", "paralisis", "miedo", "fallar", "borrador", "hoja en blanco",
            "ego", "amigdala", "ansiedad", "culpa", "escudo", "vagancia", "autoexigencia",
            "psicologia", "bloqueo", "imperfecto", "juzg", "critica", "autosabotaje",
        ),
        "strong_keywords": (
            "perfeccion", "perfeccionismo", "perfeccionista", "paralisis", "borrador",
            "hoja en blanco", "autoexigencia", "amigdala", "ego", "vagancia",
        ),
        "palette_hex": ["#12141A", "#F4F1EA", "#E63946", "#94A3B8"],
        "bg_rgb": (18, 20, 26),
        "accent_rgb": (230, 57, 70),
        "secondary_rgb": (244, 241, 234),
        "atmosphere_rgb": (54, 62, 78),
        "scene_world": "editorial_blank_page_tension",
        "scene_props": ["hoja en blanco iluminada", "tachaduras en tinta roja de corrección", "foco cenital de tensión psicológica"],
        "lighting_summary": "Claroscuro editorial de galería: foco cenital blanco frío sobre pizarra carbón y acento quirúrgico en rojo tinta.",
        "slot_directions": {
            "M1": {
                "style_profile": "PSICOLOGIA_CONFLICTO_MENTAL",
                "font_family": "heavy_block",
                "font_complement": "editorial_serif",
                "letter_form": "bloque editorial mate blanco hueso de alto contraste con acento rojo quirúrgico",
                "material": "matte_editorial_ink",
                "gradient_stops": [(254, 252, 248), (236, 232, 224), (190, 186, 178)],
                "extrusion_near": (62, 58, 56),
                "extrusion_far": (16, 16, 20),
                "extrusion_depth": 10,
                "extrusion_vec": (0.20, 0.96),
                "bevel_strength": 2.0,
                "shininess": 16.0,
                "rim_glow_rgb": (230, 57, 70),
                "bounce_rgb": (230, 57, 70),
                "bounce_from": "bottom",
                "tilt_deg": 0.0,
                "perspective_skew": 0.0,
                "stroke_rgb": (14, 14, 18),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "multilayer_shadow"],
                "particle_motif": "red_editorial_accent",
                "effects_reason": "Tipografía editorial mate sobria con trazo rojo de corrección: transmite autoexigencia psicológica sin brillo plástico.",
            },
            "M2": {
                "style_profile": "PSICOLOGIA_CONFLICTO_MENTAL",
                "font_family": "editorial_serif",
                "font_complement": "heavy_block",
                "letter_form": "tensión formal entre rojo corrección agrietado (bloqueo) y papel/acero limpio (acción imperfecta)",
                "material": "red_ink_correction",
                "right_material": "matte_editorial_ink",
                "gradient_stops": [(255, 228, 228), (234, 58, 70), (144, 20, 32)],
                "right_gradient_stops": [(255, 255, 252), (222, 246, 240), (120, 212, 198)],
                "extrusion_near": (96, 18, 28),
                "extrusion_far": (18, 8, 12),
                "extrusion_depth": 10,
                "extrusion_vec": (0.18, 0.96),
                "bevel_strength": 2.4,
                "shininess": 22.0,
                "rim_glow_rgb": (234, 58, 70),
                "right_rim_rgb": (0, 224, 198),
                "bounce_rgb": (234, 58, 70),
                "bounce_from": "bottom",
                "tilt_deg": 0.0,
                "perspective_skew": 0.0,
                "stroke_rgb": (14, 10, 14),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "cracks", "multilayer_shadow"],
                "particle_motif": "none",
                "effects_reason": "Contraste psicológico puro entre rigidez rota en rojo y liberación limpia; cero brillos distractores.",
            },
            "M3": {
                "style_profile": "TRISTEZA_NOSTALGIA",
                "font_family": "editorial_serif",
                "font_complement": "modern_grotesk",
                "letter_form": "piedra/papel envejecido con grieta sutil representando parálisis silenciosa",
                "material": "weathered_stone",
                "gradient_stops": [(248, 242, 232), (208, 194, 178), (132, 122, 112)],
                "extrusion_near": (64, 58, 54),
                "extrusion_far": (18, 16, 20),
                "extrusion_depth": 11,
                "extrusion_vec": (0.18, 0.96),
                "bevel_strength": 2.2,
                "shininess": 18.0,
                "rim_glow_rgb": (230, 57, 70),
                "bounce_rgb": (232, 184, 128),
                "bounce_from": "right",
                "tilt_deg": 0.0,
                "perspective_skew": 0.0,
                "stroke_rgb": (16, 14, 16),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "cracks", "multilayer_shadow"],
                "particle_motif": "none",
                "effects_reason": "Peso escultórico mate y fisura sutil encarnan el bloqueo emocional sin artificios.",
            },
        },
    },
    "HABITOS_PRODUCTIVIDAD": {
        "id": "HABITOS_PRODUCTIVIDAD",
        "label": "Hábitos / Productividad / Enfoque",
        "keywords": (
            "concentr", "foco", "atencion", "residuo", "distrac", "celular", "pantalla",
            "notificacion", "pestana", "bloque", "minutos", "segundos", "rutina", "habito",
            "calendario", "reloj", "tiempo", "productiv", "escritorio", "tarea", "sistema",
            "carril", "impulso", "excusa",
        ),
        "strong_keywords": (
            "concentr", "residuo", "distrac", "notificacion", "pestana", "productiv",
            "calendario", "rutina", "bloque limpio", "atencion",
        ),
        "palette_hex": ["#070B14", "#FFD400", "#00F5D4", "#9D4EDD"],
        "bg_rgb": (7, 11, 20),
        "accent_rgb": (255, 212, 0),
        "secondary_rgb": (0, 245, 212),
        "atmosphere_rgb": (22, 42, 68),
        "scene_world": "focus_desk_timer",
        "scene_props": ["temporizador / dial de minutos", "smartphone con foco robado", "pestañas orbitando", "carril de enfoque limpio"],
        "lighting_summary": "Estudio nocturno de escritorio con contraste cálido ámbar sobre sujeto frente a estímulo digital o luz turquesa de precisión.",
        "slot_directions": {
            "M1": {
                "style_profile": "URGENCIA_ATENCION",
                "font_family": "heavy_italic",
                "font_complement": "precision_tech",
                "letter_form": "oro-cromo inclinado cinético atraído hacia el estímulo",
                "material": "molten_gold_chrome",
                "gradient_stops": [(255, 252, 234), (255, 210, 26), (218, 98, 10)],
                "extrusion_near": (124, 38, 88),
                "extrusion_far": (18, 8, 34),
                "extrusion_depth": 20,
                "extrusion_vec": (-0.32, 0.94),
                "bevel_strength": 4.0,
                "shininess": 60.0,
                "rim_glow_rgb": (0, 232, 255),
                "bounce_rgb": (182, 88, 255),
                "bounce_from": "bottom",
                "tilt_deg": -4.8,
                "perspective_skew": 0.06,
                "stroke_rgb": (14, 8, 26),
                "stroke_width": 6,
                "effects": ["extrusion_3d", "bevel_relief", "scene_bounce_light", "kinetic_streaks", "multilayer_shadow", "specular_sweep"],
                "particle_motif": "electric_siphon",
                "effects_reason": "Inclinación cinética y rebote magenta-cian desde la pantalla dramatizan el secuestro involuntario del foco.",
            },
            "M2": {
                "style_profile": "DISCIPLINA_MOTIVACION",
                "font_family": "heavy_block",
                "font_complement": "precision_tech",
                "letter_form": "tensión limpia: alerta ámbar-carmesí rota (distracción) vs bloque recto titanio-turquesa (foco)",
                "material": "cracked_obsidian",
                "right_material": "brushed_titanium",
                "gradient_stops": [(255, 238, 190), (255, 104, 56), (178, 30, 118)],
                "right_gradient_stops": [(255, 255, 255), (178, 255, 244), (0, 212, 192)],
                "extrusion_near": (88, 18, 66),
                "extrusion_far": (20, 6, 28),
                "extrusion_depth": 14,
                "extrusion_vec": (-0.30, 0.94),
                "bevel_strength": 3.2,
                "shininess": 40.0,
                "rim_glow_rgb": (255, 122, 48),
                "right_rim_rgb": (0, 245, 212),
                "bounce_rgb": (176, 62, 235),
                "bounce_from": "bottom",
                "tilt_deg": 1.8,
                "perspective_skew": 0.02,
                "stroke_rgb": (18, 6, 24),
                "stroke_width": 6,
                "effects": ["extrusion_3d", "bevel_relief", "cracks", "multilayer_shadow"],
                "particle_motif": "chaos_embers_vs_calm_glints",
                "effects_reason": "Contraste legible sin glitch destructivo: fractura cálida en el caos vs acero recto y limpio en el foco.",
            },
            "M3": {
                "style_profile": "PSICOLOGIA_CONFLICTO_MENTAL",
                "font_family": "heavy_block",
                "font_complement": "precision_tech",
                "letter_form": "cristal helado fragmentado con eco fantasma del residuo mental",
                "material": "shattered_glass",
                "gradient_stops": [(245, 254, 255), (138, 234, 252), (34, 134, 174)],
                "extrusion_near": (24, 78, 108),
                "extrusion_far": (6, 18, 30),
                "extrusion_depth": 15,
                "extrusion_vec": (0.36, 0.90),
                "bevel_strength": 3.4,
                "shininess": 56.0,
                "rim_glow_rgb": (64, 232, 255),
                "bounce_rgb": (255, 196, 54),
                "bounce_from": "right",
                "tilt_deg": -1.2,
                "perspective_skew": 0.04,
                "stroke_rgb": (6, 18, 30),
                "stroke_width": 6,
                "effects": ["extrusion_3d", "bevel_relief", "crystal_cracks", "ghost_echo", "detached_shards", "multilayer_shadow"],
                "particle_motif": "glass_splinters",
                "effects_reason": "Cristal fracturado, eco fantasma y esquirlas traducen visualmente el «residuo de atención» que orbita la mente.",
            },
        },
    },
    "CIENCIA_CURIOSIDAD": {
        "id": "CIENCIA_CURIOSIDAD",
        "label": "Ciencia / Neurociencia / Curiosidades",
        "keywords": (
            "ciencia", "cientific", "experimento", "estudio", "neurona", "cerebro", "dopamina",
            "cortisol", "fisica", "biologia", "quimica", "laboratorio", "datos", "mecanismo",
            "memoria", "circuito", "adn", "cuantic", "descubr", "curiosidad", "teoria", "efecto",
        ),
        "strong_keywords": (
            "ciencia", "cientific", "experimento", "laboratorio", "neurona", "fisica",
            "biologia", "quimica", "adn", "cuantic", "teoria",
        ),
        "palette_hex": ["#06111D", "#22D3EE", "#FBBF24", "#EFF6FF"],
        "bg_rgb": (6, 17, 29),
        "accent_rgb": (34, 211, 238),
        "secondary_rgb": (251, 191, 36),
        "atmosphere_rgb": (14, 54, 86),
        "scene_world": "science_blueprint_lab",
        "scene_props": ["diagramas técnicos de plano", "retícula de medición", "lente / prisma de laboratorio"],
        "lighting_summary": "Luz limpia de laboratorio azul-cobalto con trazos de precisión cian y punto de luz tungsteno cálido.",
        "slot_directions": {
            "M1": {
                "style_profile": "CIENCIA_CURIOSIDAD",
                "font_family": "precision_tech",
                "font_complement": "receipt_mono",
                "letter_form": "tipografía técnica limpia con vidrio óptico y retículas de calibración",
                "material": "blueprint_technical_glass",
                "gradient_stops": [(244, 255, 255), (126, 236, 250), (14, 152, 186)],
                "extrusion_near": (16, 78, 108),
                "extrusion_far": (6, 20, 34),
                "extrusion_depth": 12,
                "extrusion_vec": (0.18, 0.96),
                "bevel_strength": 2.8,
                "shininess": 58.0,
                "rim_glow_rgb": (34, 211, 238),
                "bounce_rgb": (251, 191, 36),
                "bounce_from": "bottom",
                "tilt_deg": 0.0,
                "perspective_skew": 0.02,
                "stroke_rgb": (6, 18, 28),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "bevel_relief", "specular_sweep", "multilayer_shadow"],
                "particle_motif": "blueprint_ticks",
                "effects_reason": "Marcas técnicas de plano y vidrio óptico evocan investigación real sin brillos fantásticos.",
            },
            "M2": {
                "style_profile": "CIENCIA_CURIOSIDAD",
                "font_family": "precision_tech",
                "font_complement": "heavy_block",
                "letter_form": "comparativa de experimento: hipótesis ámbar vs hallazgo cian óptico",
                "material": "matte_editorial_ink",
                "right_material": "blueprint_technical_glass",
                "gradient_stops": [(255, 246, 218), (251, 191, 36), (176, 106, 14)],
                "right_gradient_stops": [(244, 255, 255), (126, 236, 250), (14, 152, 186)],
                "extrusion_near": (86, 56, 14),
                "extrusion_far": (14, 16, 24),
                "extrusion_depth": 11,
                "extrusion_vec": (0.18, 0.96),
                "bevel_strength": 2.4,
                "shininess": 38.0,
                "rim_glow_rgb": (251, 191, 36),
                "right_rim_rgb": (34, 211, 238),
                "bounce_rgb": (34, 211, 238),
                "bounce_from": "bottom",
                "tilt_deg": 0.0,
                "perspective_skew": 0.0,
                "stroke_rgb": (8, 16, 26),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "bevel_relief", "multilayer_shadow"],
                "particle_motif": "blueprint_ticks",
                "effects_reason": "Estética de diagrama comparativo experimental.",
            },
            "M3": {
                "style_profile": "CIENCIA_CURIOSIDAD",
                "font_family": "receipt_mono",
                "font_complement": "precision_tech",
                "letter_form": "monolito de precisión técnica con blanco instrumental",
                "material": "matte_editorial_ink",
                "gradient_stops": [(248, 252, 255), (212, 232, 246), (138, 174, 206)],
                "extrusion_near": (26, 52, 78),
                "extrusion_far": (6, 14, 24),
                "extrusion_depth": 10,
                "extrusion_vec": (0.18, 0.96),
                "bevel_strength": 2.2,
                "shininess": 30.0,
                "rim_glow_rgb": (34, 211, 238),
                "bounce_rgb": (251, 191, 36),
                "bounce_from": "right",
                "tilt_deg": 0.0,
                "perspective_skew": 0.0,
                "stroke_rgb": (6, 16, 26),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "multilayer_shadow"],
                "particle_motif": "none",
                "effects_reason": "Máxima claridad científica sin decoración innecesaria.",
            },
        },
    },
    "MOTIVACION_DISCIPLINA": {
        "id": "MOTIVACION_DISCIPLINA",
        "label": "Motivación / Disciplina / Transformación",
        "keywords": (
            "disciplina", "constancia", "voluntad", "entrenar", "gimnasio", "fuerza",
            "superar", "transforma", "irreconocible", "esfuerzo", "decision", "accion",
            "ganar", "coraje", "resistencia", "habitos", "acero", "cumplir", "palabra",
        ),
        "strong_keywords": (
            "disciplina", "constancia", "entrenar", "gimnasio", "irreconocible", "coraje", "acero",
        ),
        "palette_hex": ["#0C0E12", "#E2E8F0", "#F97316", "#14B8A6"],
        "bg_rgb": (12, 14, 18),
        "accent_rgb": (249, 115, 22),
        "secondary_rgb": (226, 232, 240),
        "atmosphere_rgb": (42, 46, 54),
        "scene_world": "monolith_forge_discipline",
        "scene_props": ["haz diagonal arquitectónico", "bloques de concreto/acero", "silueta en ascenso"],
        "lighting_summary": "Luz arquitectónica dura en diagonal sobre concreto oscuro con acento forja ámbar-naranja y filo metálico.",
        "slot_directions": {
            "M1": {
                "style_profile": "DISCIPLINA_MOTIVACION",
                "font_family": "heavy_block",
                "font_complement": "condensed_poster",
                "letter_form": "monolito de hierro forjado con extrusión arquitectónica profunda",
                "material": "forged_monolith_iron",
                "gradient_stops": [(248, 250, 252), (186, 196, 208), (82, 92, 108)],
                "extrusion_near": (48, 54, 66),
                "extrusion_far": (10, 12, 16),
                "extrusion_depth": 22,
                "extrusion_vec": (0.28, 0.95),
                "bevel_strength": 3.8,
                "shininess": 46.0,
                "rim_glow_rgb": (249, 115, 22),
                "bounce_rgb": (249, 115, 22),
                "bounce_from": "bottom",
                "tilt_deg": -2.0,
                "perspective_skew": 0.05,
                "stroke_rgb": (10, 12, 16),
                "stroke_width": 6,
                "effects": ["extrusion_3d", "bevel_relief", "specular_sweep", "multilayer_shadow"],
                "particle_motif": "none",
                "effects_reason": "Peso escultórico en hierro forjado con contraluz cálido; transmite solidez sin pirotecnia.",
            },
            "M2": {
                "style_profile": "DISCIPLINA_MOTIVACION",
                "font_family": "condensed_poster",
                "font_complement": "heavy_block",
                "letter_form": "contraste seco: piedra desgastada (excusa) vs acero forjado brillante (acción)",
                "material": "weathered_stone",
                "right_material": "forged_monolith_iron",
                "gradient_stops": [(232, 222, 210), (176, 162, 148), (94, 86, 80)],
                "right_gradient_stops": [(255, 250, 240), (249, 146, 48), (192, 68, 12)],
                "extrusion_near": (58, 52, 48),
                "extrusion_far": (14, 14, 18),
                "extrusion_depth": 14,
                "extrusion_vec": (0.22, 0.96),
                "bevel_strength": 3.0,
                "shininess": 44.0,
                "rim_glow_rgb": (196, 178, 158),
                "right_rim_rgb": (249, 115, 22),
                "bounce_rgb": (249, 115, 22),
                "bounce_from": "bottom",
                "tilt_deg": 0.0,
                "perspective_skew": 0.0,
                "stroke_rgb": (12, 12, 16),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "bevel_relief", "multilayer_shadow"],
                "particle_motif": "none",
                "effects_reason": "Oposición sobria de materiales (piedra apagada vs forja encendida) sin ornamentos innecesarios.",
            },
            "M3": {
                "style_profile": "DISCIPLINA_MOTIVACION",
                "font_family": "heavy_block",
                "font_complement": "precision_tech",
                "letter_form": "bloque firme de titanio cepillado recto con reflejo limpio",
                "material": "brushed_titanium",
                "gradient_stops": [(252, 255, 255), (186, 224, 232), (82, 128, 146)],
                "extrusion_near": (36, 58, 72),
                "extrusion_far": (10, 16, 24),
                "extrusion_depth": 16,
                "extrusion_vec": (0.22, 0.96),
                "bevel_strength": 3.4,
                "shininess": 54.0,
                "rim_glow_rgb": (20, 184, 166),
                "bounce_rgb": (249, 115, 22),
                "bounce_from": "right",
                "tilt_deg": 0.0,
                "perspective_skew": 0.02,
                "stroke_rgb": (8, 14, 20),
                "stroke_width": 5,
                "effects": ["extrusion_3d", "bevel_relief", "specular_sweep", "multilayer_shadow"],
                "particle_motif": "none",
                "effects_reason": "Geometría impecable y metal cepillado para reforzar determinación y orden.",
            },
        },
    },
}


# ---------------------------------------------------------------------------
# 2. Semantic Theme Classifier & Dynamic Custom Synthesizer
# ---------------------------------------------------------------------------

def _synthesize_custom_universe(title: str, script_text: str, objects: list[str]) -> dict[str, Any]:
    """Build a fresh semantic art direction for any unforeseen topic outside the 7 core universes."""
    f = _fold(f"{title} {script_text}")
    warm = any(k in f for k in ("amor", "relacion", "familia", "fuego", "pasion", "ira", "enojo", "verano", "sol"))
    dark_tense = any(k in f for k in ("toxica", "manipul", "mentira", "traicion", "secreto", "peligro", "guerra", "crisis"))

    if dark_tense:
        bg_rgb = (16, 10, 14)
        accent_rgb = (224, 64, 86)
        sec_rgb = (242, 234, 222)
        mat_m1 = "red_ink_correction"
        font_m1 = "editorial_serif"
        label = "Dirección Semántica Adaptativa · Drama / Tensión"
    elif warm:
        bg_rgb = (20, 14, 10)
        accent_rgb = (242, 162, 54)
        sec_rgb = (248, 240, 228)
        mat_m1 = "weathered_stone"
        font_m1 = "editorial_serif"
        label = "Dirección Semántica Adaptativa · Humano / Cálido"
    else:
        bg_rgb = (12, 16, 22)
        accent_rgb = (234, 198, 92)
        sec_rgb = (232, 240, 248)
        mat_m1 = "matte_editorial_ink"
        font_m1 = "modern_grotesk"
        label = "Dirección Semántica Adaptativa · Editorial Contemporáneo"

    base = dict(SEMANTIC_UNIVERSES["PSICOLOGIA_PERFECCIONISMO"])
    base["id"] = "CUSTOM_SEMANTIC"
    base["label"] = label
    base["bg_rgb"] = bg_rgb
    base["accent_rgb"] = accent_rgb
    base["secondary_rgb"] = sec_rgb
    base["palette_hex"] = [
        f"#{bg_rgb[0]:02X}{bg_rgb[1]:02X}{bg_rgb[2]:02X}",
        f"#{accent_rgb[0]:02X}{accent_rgb[1]:02X}{accent_rgb[2]:02X}",
        f"#{sec_rgb[0]:02X}{sec_rgb[1]:02X}{sec_rgb[2]:02X}",
    ]
    base["scene_world"] = "custom_editorial_stage"
    base["scene_props"] = objects[:3] or ["escenario editorial limpio", "luz focal direccional"]
    base["lighting_summary"] = f"Iluminación adaptada al tono del tema ({label}) con foco limpio sobre el personaje."
    slots = {k: dict(v) for k, v in base["slot_directions"].items()}
    slots["M1"]["font_family"] = font_m1
    slots["M1"]["material"] = mat_m1
    slots["M1"]["rim_glow_rgb"] = accent_rgb
    slots["M1"]["particle_motif"] = "none"
    slots["M1"]["effects_reason"] = "Diseño editorial limpio adaptado al tema específico sin partículas gratuitas."
    base["slot_directions"] = slots
    return base


def resolve_semantic_art_direction(
    *,
    title: str = "",
    tema: str = "",
    script_text: str = "",
    objects: list[str] | None = None,
    characters: list[str] | None = None,
) -> dict[str, Any]:
    """Analyze episode content semantically and return a complete art-direction brief.

    Never hardcodes a single look across themes. Scores all 7 semantic universes against
    title + tema + full script (weighting title/tema 2.5x and strong domain markers 3x)
    and synthesizes a custom direction if no universe reaches confidence threshold.
    """
    title_f = _fold(f"{title} {tema}")
    body_f = _fold(script_text)
    objs = list(objects or [])
    chars = list(characters or ["EL_AHORA", "EL_MANANA", "EL_HOY"])

    scores: dict[str, float] = {}
    matched_terms: dict[str, list[str]] = {}
    for uid, spec in SEMANTIC_UNIVERSES.items():
        sc = 0.0
        hits: list[str] = []
        for kw in spec["keywords"]:
            in_title = kw in title_f
            in_body = kw in body_f
            if in_title or in_body:
                hits.append(kw)
                is_strong = kw in spec.get("strong_keywords", ())
                w = 3.0 if is_strong else 1.2
                if in_title:
                    sc += w * 2.4
                if in_body:
                    sc += w
        scores[uid] = round(sc, 2)
        matched_terms[uid] = sorted(set(hits))[:10]

    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    best_id, best_score = ranked[0]
    second_id, second_score = ranked[1] if len(ranked) > 1 else ("", 0.0)

    if best_score < 3.5:
        universe = _synthesize_custom_universe(title or tema, script_text, objs)
        chosen_id = "CUSTOM_SEMANTIC"
        reason = (
            f"Temática fuera de los 7 arquetipos base (mejor coincidencia={best_id} con {best_score} pts); "
            f"se sintetizó una dirección editorial a medida ({universe['label']})."
        )
    else:
        universe = SEMANTIC_UNIVERSES[best_id]
        chosen_id = best_id
        terms_str = ", ".join(matched_terms[best_id][:6])
        reason = (
            f"Tema clasificado semánticamente como '{universe['label']}' "
            f"(señales detectadas: {terms_str}; puntaje={best_score} vs {second_id}={second_score})."
        )

    return {
        "engine_version": ENGINE_VERSION,
        "universe_id": chosen_id,
        "universe_label": universe["label"],
        "secondary_universe_id": second_id if second_score >= 3.0 else "",
        "scores": scores,
        "matched_signals": matched_terms.get(chosen_id, []),
        "selection_reason": reason,
        "palette_hex": list(universe["palette_hex"]),
        "bg_rgb": list(universe["bg_rgb"]),
        "accent_rgb": list(universe["accent_rgb"]),
        "secondary_rgb": list(universe["secondary_rgb"]),
        "atmosphere_rgb": list(universe["atmosphere_rgb"]),
        "scene_world": universe["scene_world"],
        "scene_props": list(universe["scene_props"]),
        "lighting_summary": universe["lighting_summary"],
        "characters_preserved": chars,
        "slot_directions": {k: dict(v) for k, v in universe["slot_directions"].items()},
    }


def apply_editorial_promises(art_dir: dict[str, Any], selections: list[dict[str, Any]]) -> dict[str, Any]:
    """Constrain the existing visual universe with the selected, evidenced promise.

    This never changes character roles, wardrobe, reference paths or palettes.
    """
    import copy
    result = copy.deepcopy(art_dir)
    for selection in selections:
        handoff = selection.get("art_handoff")
        if not handoff:
            continue
        slot = result["slot_directions"].setdefault(selection["slot_id"], {})
        slot["editorial_promise"] = handoff
        slot["effects_reason"] = f"{slot.get('effects_reason', '')} Promesa: {handoff['dominant_text']}. Evidencia: {', '.join(handoff['evidence_ids'])}."
    result["editorial_identity_policy"] = "preserve_canonical_references"
    return result


def get_slot_art_direction(art_dir: dict[str, Any], slot_id: str) -> dict[str, Any]:
    """Return the concrete slot art-direction spec (M1/M2/M3) with all 10 mandatory design decisions."""
    sid = str(slot_id or "M1").upper()
    slots = art_dir.get("slot_directions") or {}
    base = dict(slots.get(sid) or slots.get("M1") or SEMANTIC_UNIVERSES["HABITOS_PRODUCTIVIDAD"]["slot_directions"]["M1"])
    base["universe_id"] = art_dir.get("universe_id", "HABITOS_PRODUCTIVIDAD")
    base["universe_label"] = art_dir.get("universe_label", "")
    base["scene_world"] = art_dir.get("scene_world", "focus_desk_timer")
    base["scene_props"] = list(art_dir.get("scene_props") or [])
    base["lighting_summary"] = art_dir.get("lighting_summary", "")
    base["bg_rgb"] = list(art_dir.get("bg_rgb") or [7, 11, 20])
    base["accent_rgb"] = list(art_dir.get("accent_rgb") or [255, 212, 0])
    base["secondary_rgb"] = list(art_dir.get("secondary_rgb") or [0, 245, 212])
    base["atmosphere_rgb"] = list(art_dir.get("atmosphere_rgb") or [22, 42, 68])
    return base
