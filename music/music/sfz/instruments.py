import os

"""Map imscomp instrument names to VPO (Virtual Playing Orchestra) SFZ files.

imscomp's ``--sfzpipecsv`` mode emits one CSV per instrument, named after the GM
instrument name (lowercased, e.g. ``french horn``, ``pizzicato strings``). This
module maps those names to the appropriate VPO .sfz patch so the ``gcs2sfz``
renderer can load a real sample library instead of the GM GeneralUser synth.

VPO library root (set at look-up time, not hardcoded here):
    music/sfz/library/VPO/Virtual-Playing-Orchestra3/

Family folders: Brass/, Strings/, Woodwinds/, Percussion/, Keys/, Vocals/

Naming convention in VPO:
    <instrument>-<SOLO|SEC>-<articulation>.sfz
    - SOLO = single player, SEC = section (ensemble)
    - articulation: sustain, normal-mod-wheel, accent, staccato, pizzicato,
      tremolo (strings), KS-Cn (key-switch / all articulations on one patch)

Defaults chosen: section (SEC) patches where available (orchestral feel),
sustain articulation (continuous lines). If a piece has no pitch data for an
instrument, the note velocity drives the sample.
"""

# Emitted GM instrument name (lowercased) -> relative path under the VPO root.
# Absolute paths containing no slash are treated as one-shot sample files kept
# in music/sfz/library/... (see EFFECT_* below).
MAP = {
    # ---- Woodwinds ---------------------------------------------------------
    "flute":            ("Woodwinds", "flute-SEC-sustain.sfz"),
    "oboe":             ("Woodwinds", "oboe-SEC-sustain.sfz"),
    "clarinet":         ("Woodwinds", "clarinet-SEC-sustain.sfz"),
    "bassoon":          ("Woodwinds", "bassoon-SEC-sustain.sfz"),
    "piccolo":          ("Woodwinds", "piccolo-SOLO-sustain.sfz"),
    "english horn":     ("Woodwinds", "english-horn-SOLO-sustain.sfz"),

    # ---- Brass -------------------------------------------------------------
    "french horn":      ("Brass", "french-horn-SEC-sustain.sfz"),
    "trumpet":          ("Brass", "trumpet-SEC-sustain.sfz"),
    "trombone":         ("Brass", "trombone-SEC-sustain.sfz"),
    "bass trombone":    ("Brass", "bass-trombone-SOLO-sustain.sfz"),
    "tuba":             ("Brass", "tuba-SOLO-sustain.sfz"),
    "brass section":    ("Brass", "all-brass-SEC-sustain.sfz"),

    # ---- Strings -----------------------------------------------------------
    "violin":           ("Strings", "1st-violin-SEC-sustain.sfz"),
    "viola":            ("Strings", "viola-SEC-sustain.sfz"),
    "cello":            ("Strings", "cello-SEC-sustain.sfz"),
    "contrabass":       ("Strings", "bass-SEC-sustain.sfz"),
    "pizzicato strings":("Strings", "all-strings-SEC-pizzicato.sfz"),

    # ---- Percussion --------------------------------------------------------
    "timpani":          ("Percussion", "timpani-hit.sfz"),

    "gong":             ("libs/Other", "gong.sfz"),

    # ---- VPO patches for GM percussion/effects where they map cleanly -------
    "glockenspiel":     ("Percussion", "glockenspiel.sfz"),
    "xylophone":        ("Percussion", "xylophone.sfz"),
    "tubular bells":    ("Percussion", "tubular-bells.sfz"),
    "vibraphone":       ("Percussion", "vibraphone-open.sfz"),

    # ---- One-shot effects (no orchestral VPO sample) -----------------------
    # These are rendered from the standalone WAV files in library/EFFECTS/.
    "canon":            "EFFECTS/canon.wav",
    "gunshot":          "EFFECTS/gunshot.wav",
    "explosion":        "EFFECTS/explosion.wav",
    "church bells":     "EFFECTS/church-bells.wav",
}

# One-shot effects whose placements are trimmed to their SCORED duration
# (start-column dur) instead of ringing out in full. The church-bells sample is
# a 31.6s sustained peal; the score strikes it as short notes, so full-ring
# placement smears the bells over the whole finale and on past the canon.
# cannon/gunshot/explosion keep their full tails (the boom IS the sound).
ONESHOT_TRIM_TO_DUR = {
    "church bells",
}

# cymbal / drumkit GM names that map to VPO percussion (rough).
# KIT_FALLBACK maps name -> patch; KIT_KEY additionally pins the MIDI key each
# drum must be voiced on. imscomp emits the GM drum key (35 bass, 38 snare, 49
# crash, 54 tambourine, 81 triangle, ...) but the VPO patches are voiced on
# their own keys (e.g. bassdrum.sfz on c2/d2, snare.sfz on c3..), so the pitch
# in the CSV would hit no region (silent). KIT_KEY overrides the written note
# with the patch's fixed key, ignoring the score pitch (audio renders, and every
# drum of a kind sounds identical as a one-shot should).
KIT_FALLBACK = {
    "acoustic bass drum": "Percussion/bassdrum.sfz",
    "acoustic snare":     "Percussion/snare.sfz",
    "crash cymbal 1":     "Percussion/cymbals.sfz",
    "crash cymbal 2":     "Percussion/cymbals.sfz",
    "ride cymbal 1":      "Percussion/cymbals.sfz",
    "ride cymbal 2":      "Percussion/cymbals.sfz",
    "tambourine":         "Percussion/misc.sfz",
    "triangle":           "Percussion/misc.sfz",
    "open triangle":      "Percussion/misc.sfz",
}

# Patch key each KIT_FALLBACK drum must be voiced on (see the comment above).
# Chosen to land on a generic hit sound from the VPO registers:
#   bassdrum.sfz  c2 (36)  or  d2 (38)   -> c2 for the plain SSO hit
#   snare.sfz     c3 (48)  (snare-lh mf/ff hit)
#   cymbals.sfz   f#4 (66) (cymbal-crash1) for crash; g#4 (68) (susCymb1 hit) for ride
#   misc.sfz      a2 (45)  (Triangle3 hit) for triangle; f#3 (54) (Tamb1 hit) for tambourine
KIT_KEY = {
    "acoustic bass drum": 36,      # c2
    "acoustic snare":     48,      # c3
    "crash cymbal 1":     66,      # f#4
    "crash cymbal 2":     66,      # f#4
    "ride cymbal 1":      68,      # g#4
    "ride cymbal 2":      68,      # g#4
    "tambourine":         54,      # f#3
    "triangle":           45,      # a2
    "open triangle":      45,      # a2
}

# GM program numbers for instruments with no VPO/one-shot mapping. Rendered via
# the GeneralUser.sf2 fallback in gcs2sfz (--sf2). Keyed by the normalized
# (underscores->spaces, lowercased) instrument name; anything unmapped defaults
# to program 0 (Acoustic Grand Piano).
GM_PROGRAM = {
    "acoustic grand piano": 0,
    "grand piano": 0,
    "bell tower": 14,          # tubular bells
    "church bell": 14,
}
GM_DEFAULT = 0


def gm_program(instrument_name: str) -> int:
    name = (instrument_name or "").strip().lower().replace("_", " ")
    return GM_PROGRAM.get(name, GM_DEFAULT)


def kit_key(instrument_name: str):
    """Return the fixed MIDI key a drum instrument must be voiced on, or None.

    imscomp emits GM drum keys (35 bass, 38 snare, ...) in the CSV, but the VPO
    drum patches are voiced on their own keys (bassdrum c2=36, snare c3=48,
    ...). Notes played at the wrong key hit no region -> silent. When a piece
    later plays BOTH drums of one kind (e.g. two bass drums) they share the CSV
    pitch, but a one-shot drum ignores pitch anyway, so a single fixed key per
    instrument is both correct and simplest.
    """
    name = (instrument_name or "").strip().lower().replace("_", " ")
    return KIT_KEY.get(name)


def vpo_rel_path(instrument_name: str) -> str:
    """Return the VPO-relative path (no leading slash) for an instrument name.

    Result is relative to the VPO root directory, e.g.
    "Strings/1st-violin-SEC-sustain.sfz". One-shots return a path still relative
    to the main library root (music/sfz/library).
    """
    name = (instrument_name or "").strip().lower()
    # imscomp's CSV filenames use underscores (french_horn, pizzicato_strings);
    # the MAP keys use spaces (french horn, pizzicato strings). Normalize.
    name = name.replace("_", " ")
    hit = MAP.get(name)
    if hit is None:
        hit = KIT_FALLBACK.get(name)
    if hit is None:
        # Unknown instrument: return None so caller can fall back to GM sf2.
        return None
    if isinstance(hit, str):
        # one-shot (EFFECTS/...)
        return hit
    family, filename = hit
    return f"{family}/{filename}"


VPO_ROOT = "Virtual-Playing-Orchestra3"


def resolve(root_library: str, instrument_name: str):
    """Resolve an instrument to an absolute SFZ/WAV path under library root.

    One-shots (EFFECTS/...) live at the library root itself, not inside the
    VPO tree, so they are joined directly under root_library.
    """
    rel = vpo_rel_path(instrument_name)
    if rel is None:
        return None
    if rel.startswith("EFFECTS/"):
        return os.path.join(root_library, rel)
    return os.path.join(root_library, VPO_ROOT, rel)


# Per-instrument loudness normalization to the piano, keyed by the score's
# expression value (vol, 0..127): gain in dB applied to the note's emitted CC11
# so the instrument's rendered loudness matches the piano's at that level.
# Measured from ims/test-volume-levels against the acoustic_grand_piano stem
# (2026-09-17); see DEVIN-2026-09-17-sfz-drums-loudness.md. Points are
# interpolated linearly in vol (and in dB) so crescendos/diminuendos glide
# between levels. The keys are the measured emitted CC11 values (see
# NAMED_LEVELS below for their named-level correspondence, e.g. vol 30 = pppp);
# the effective per-instrument levels are therefore exactly the named dynamics
# and every moment between them. Levels the test can't measure (instrument
# silent, e.g. the out-of-range piccolo/timpani high notes) are simply absent
# -> gain 0. piccolo/tuba/timpani (2026-09-21) were measured with fixed-pitch
# probes at in-range notes (test-volume-levels' pitches 60-69 are silent for
# them) and PCM RMS compared against the piano probe at the same pitch; see
# DEVIN-2026-09-21-sfz-tubatimpanipiccolo.md.
LEVEL_GAIN = {
    "acoustic_bass_drum": [(28, 12.1), (38, 20.1), (48, 15.7), (59, 9.5), (68, 8.0), (82, 6.9), (89, 2.5), (102, 1.6), (111, 1.0), (118, -1.5), (127, -3.4)],
    "acoustic_snare": [(48, 25.7), (59, 19.8), (68, 19.2), (82, 14.0), (89, 12.7), (102, 12.4), (111, 12.0), (118, 9.1), (127, 7.7)],
    "bassoon": [(28, 12.8), (38, 23.3), (48, 21.5), (59, 16.9), (68, 6.6), (82, 8.0), (89, 9.0), (102, 9.1), (111, 9.6), (118, 1.7), (127, 0.6)],
    "brass_section": [(38, 22.4), (48, 19.4), (59, 14.2), (68, 17.0), (82, 7.3), (89, 5.7), (102, 4.3), (111, 2.1), (118, 2.2), (127, 2.5)],
    "cello": [(38, 20.9), (48, 14.7), (59, 12.2), (68, 12.0), (82, 8.5), (89, 6.7), (102, 4.4), (111, 4.5), (118, 5.4), (127, 4.7)],
    "clarinet": [(28, 12.3), (38, 22.3), (48, 16.4), (59, 9.9), (68, 10.5), (82, 5.6), (89, 5.3), (102, 4.9), (111, 4.5), (118, 2.3), (127, 1.2)],
    "contrabass": [(28, 12.9), (38, 21.8), (48, 16.9), (59, 13.8), (68, 13.9), (82, 11.2), (89, 9.0), (102, 7.4), (111, 4.5), (118, 3.9), (127, 3.9)],
    "crash_cymbal_1": [(48, 21.8), (59, 20.4), (68, 14.5), (82, 10.8), (89, 7.7), (102, 7.7), (111, 5.8), (118, 5.6), (127, 2.0)],
    "english_horn": [(28, 14.4), (38, 19.4), (48, 19.3), (59, 17.6), (68, 3.7), (82, 6.2), (89, 12.8), (102, 8.0), (111, 8.1), (118, 4.1), (127, 3.3)],
    "flute": [(38, 22.8), (48, 17.1), (59, 20.4), (68, 21.8), (82, 19.3), (89, 15.3), (102, 9.3), (111, 8.7), (118, 12.2), (127, 9.7)],
    "french_horn": [(38, 22.3), (48, 16.1), (59, 10.8), (68, 11.6), (82, 9.6), (89, 6.3), (102, 8.4), (111, 6.5), (118, 2.7), (127, 2.7)],
    "oboe": [(38, 24.4), (48, 22.5), (59, 18.1), (68, 12.1), (82, 13.9), (89, 9.8), (102, 11.7), (111, 13.6), (118, 6.7), (127, 8.7)],
    "open_triangle": [(48, 27.4), (59, 23.7), (68, 21.5), (82, 21.3), (89, 20.4), (102, 17.5), (111, 19.1), (118, 16.1), (127, 15.8)],
    "piano": [(28, -3.7), (38, -3.2), (48, 1.1), (59, 0.5), (68, -0.5), (82, -0.4), (89, -1.3), (102, 0.4), (111, 0.5), (118, 0.1), (127, 0.5)],
    "piccolo": [(28, 10.7), (38, 15.2), (48, 12.0), (59, 11.1), (68, 10.5), (82, 9.3), (89, 6.5), (102, 4.9), (111, 2.0), (118, 0.8), (127, -1.1)],
    "pizzicato_strings": [(38, 23.4), (48, 21.2), (59, 15.1), (68, 10.4), (82, 12.0), (89, 9.6), (102, 8.3), (111, 8.6), (118, 4.8), (127, 5.5)],
    "tambourine": [(38, 24.9), (48, 19.9), (59, 14.9), (68, 13.2), (82, 13.6), (89, 13.9), (102, 14.3), (111, 13.3), (118, 12.2), (127, 10.7)],
    "timpani": [(28, 17.7), (38, 24.4), (48, 23.3), (59, 20.3), (68, 18.1), (82, 16.2), (89, 13.1), (102, 11.2), (111, 9.0), (118, 7.5), (127, 5.2)],
    "trombone": [(38, 22.2), (48, 14.6), (59, 14.2), (68, 9.3), (82, 8.0), (89, 4.2), (102, 4.4), (111, 4.2), (118, 0.9), (127, 0.2)],
    "trumpet": [(38, 22.1), (48, 14.8), (59, 14.9), (68, 10.5), (82, 14.0), (89, 8.5), (102, 6.1), (111, 4.2), (118, 6.5), (127, 3.6)],
    "tuba": [(28, 17.0), (38, 16.0), (48, 11.0), (59, 8.0), (68, 5.8), (82, 3.5), (89, 1.0), (102, -0.2), (111, -3.3), (118, -4.3), (127, -5.8)],
    "viola": [(38, 16.6), (48, 17.5), (59, 12.8), (68, 10.2), (82, 11.3), (89, 9.6), (102, 6.1), (111, 4.4), (118, -0.4), (127, -2.5)],
    "violin": [(38, 24.1), (48, 25.0), (59, 23.3), (68, 25.6), (82, 22.3), (89, 19.3), (102, 18.2), (111, 16.3), (118, 16.9), (127, 13.1)],
}

# Guard rails: the table is a first-order fit from single notes per level and
# the out-of-range instruments measure as silence (huge apparent gain). Cap the
# correction so a bad row can never blow up a render.
LEVEL_GAIN_MIN_DB = -6.0
LEVEL_GAIN_MAX_DB = 30.0


def level_gain_db(instrument_name: str, vol: int) -> float:
    """Per-instrument CC11 gain (dB) for a score expression value ``vol``.

    Returns 0.0 for unmapped instruments (incl. the out-of-range ones the test
    can't measure, and one-shots). Points are interpolated linearly in vol and
    dB; outside the measured range the nearest point is held.
    """
    name = (instrument_name or "").strip().lower().replace(" ", "_")
    pts = LEVEL_GAIN.get(name)
    if not pts:
        return 0.0
    return _interp_gain(pts, vol)


def base_gain_db(instrument_name: str) -> float:
    """Flat stem gain (dB) for an instrument: its gain at the loudest level.

    The per-level correction is emitted through CC11, but the predistorted CC11
    is already near 127 at the top dynamics, so a large boost there cannot be
    added any other way. Splitting the correction into a flat stem gain (taken
    at vol=127, where CC11 has no headroom) plus a CC11 residual (for the lower
    levels, which do have headroom) lets the full curve be realized. Applied
    alongside GCS2SFZ_GAIN in main().
    """
    return level_gain_db(instrument_name, 127)


def _interp_gain(pts, vol: int) -> float:
    if vol <= pts[0][0]:
        g = pts[0][1]
    elif vol >= pts[-1][0]:
        g = pts[-1][1]
    else:
        g = pts[-1][1]
        for (v0, g0), (v1, g1) in zip(pts, pts[1:]):
            if v0 <= vol <= v1:
                f = (vol - v0) / (v1 - v0) if v1 > v0 else 0.0
                g = g0 + (g1 - g0) * f
                break
    return max(LEVEL_GAIN_MIN_DB, min(LEVEL_GAIN_MAX_DB, g))


# ---------------------------------------------------------------------------
# Named dynamic levels. imscomp's v<name> variables default to these CC11
# values (its vlprint map: ppppp=0, pppp=30, ppp=40, pp=50, p=60, mp=70, mf=80,
# f=90, ff=100, fff=110, ffff=120, fffff=127); a score's vol(mp) therefore
# emits CC11 ~70. LEVEL_GAIN rows above are keyed by the measured emitted
# values, which land on or between the named grid, so interpolation already
# gives every named level its per-instrument loudness and cresc/dim ramps glide
# between them. dynamic_vol()/level_gain_db_named() express that correspondence
# explicitly; crescendo/diminuendo between levels are supported because all the
# per-instrument tables interpolate linearly in vol.
NAMED_LEVELS = [
    ("ppppp", 0), ("pppp", 30), ("ppp", 40), ("pp", 50), ("p", 60),
    ("mp", 70), ("mf", 80), ("f", 90), ("ff", 100), ("fff", 110),
    ("ffff", 120), ("fffff", 127),
]

NAMED_LEVEL_VOL = {name: vol for name, vol in NAMED_LEVELS}


def dynamic_vol(level: str):
    """Return the score CC11 value for a named dynamic (``ppp``, ``mp``, ...)."""
    return NAMED_LEVEL_VOL.get((level or "").strip())


def level_gain_db_named(instrument_name: str, level: str) -> float:
    """level_gain_db() keyed by a named dynamic instead of a vol value."""
    vol = dynamic_vol(level)
    if vol is None:
        return 0.0
    return level_gain_db(instrument_name, vol)


# Per-instrument note-velocity mapping, keyed by vol (0..127) with linear
# interpolation for cresc/dim, exactly like LEVEL_GAIN. The score's velocity
# already scales with the dynamic; this per-instrument table lets each
# instrument place its named pp..fff into the sample-library velocity layers it
# actually has (e.g. a quiet patch that only triggers its loud layer at high
# velocity can be boosted in ppp/p/pp without touching the CC11 loudness
# curve). Absent row = identity (1.0). Calibrated 2026-09-20; see
# DEVIN-2026-09-20-sfz-level-velocity.md.
#
# IMPORTANT CAVEAT: the VPO MAP patches above set NO amp_veltrack, so sfizz's
# default velocity->amplitude tracking is active in all of them. Velocity is
# therefore a LOUDNESS knob everywhere, not just a layer selector (a clean
# fixed-CC11 violin sweep moved RMS ~-70 -> -38 dB over vel 20..127). Any row
# != identity changes loudness, so LEVEL_GAIN (calibrated at vel=vol) must be
# re-fit wherever velocity moves.
#
# Strategy (surgical layer-only): populate rows only for the instruments that
# have REAL velocity layers in their *-SEC-*.sfz patch (verified from the
# region/group structure, boundaries listed per row); the multipliers are close
# to identity because the named-dynamic grid (mp=70 < 75 < mf=80; pizz
# pp=50 < 54 < p=60 < 62 < mp=70) was already designed to straddle them. The
# value is explicit per-layer anchoring with margin for imscomp's humanize
# velocity jitter (+/-3), mechanically placing each named dynamic in the layer
# range it belongs to regardless of small table drift.
#
# The remaining instruments are single-layer (no velocity layers: all velocity
# does is change loudness, i.e. a redundant duplicate of LEVEL_GAIN, and any
# row there would force a needless LEVEL_GAIN re-fit). They are intentionally
# ABSENT (identity): flute oboe clarinet bassoon piccolo english_horn
# bass_trombone tuba violin viola cello contrabass, plus all percussion and
# one-shots. Do NOT add rows for them without first adding velocity layers to
# their patches (or a loudness rationale).
LEVEL_VELOCITY = {
    # 75 crossfade into the loud layer (xfin_lovel=75 xfin_hivel=127):
    # below 75 soft layer only. All named dynamics below 75 except mp, which
    # sits 5 below the edge; anchor mp 70 -> 68 so +/-3 jitter still stays
    # clear. mf..fffff land across 75-127 identically.
    "french_horn": [(0, 1.0), (30, 1.0), (40, 1.0), (50, 1.0), (60, 1.0),
                    (70, 0.97), (80, 1.0), (90, 1.0), (100, 1.0), (110, 1.0),
                    (120, 1.0), (127, 1.0)],
    "trumpet":     [(0, 1.0), (30, 1.0), (40, 1.0), (50, 1.0), (60, 1.0),
                    (70, 0.97), (80, 1.0), (90, 1.0), (100, 1.0), (110, 1.0),
                    (120, 1.0), (127, 1.0)],
    # Mixed per-pitch-range patch with both 75/127 and 75/90 crossfades; the
    # high-level 75 boundary is shared with french_horn/trumpet, so treat it
    # as a 75 boundary.
    "brass_section": [(0, 1.0), (30, 1.0), (40, 1.0), (50, 1.0), (60, 1.0),
                      (70, 0.97), (80, 1.0), (90, 1.0), (100, 1.0), (110, 1.0),
                      (120, 1.0), (127, 1.0)],
    # Piano samples xfout 75-90, forte samples xfin 75-90: below 75 piano
    # only, above 90 forte only. mp anchors 70 -> 68 (clear of 75); f sits on
    # the 90 xfade top edge (jitter 87-93 could drop into the blend), so anchor
    # f 90 -> 93 for a consistent full-forte sound; mf stays in the 75-90 blend.
    "trombone":    [(0, 1.0), (30, 1.0), (40, 1.0), (50, 1.0), (60, 1.0),
                    (70, 0.97), (80, 1.0), (90, 1.03), (100, 1.0), (110, 1.0),
                    (120, 1.0), (127, 1.0)],
    # Soft pluck below 54, 54-62 crossfade into the loud pluck (hivel=62 /
    # xfin_lovel=54). pp=50 stays clear of 54 (50+3); p=60 straddles 62
    # (jitter 57-63), so anchor p 60 -> 58 to center the crossfade; mp=70 is
    # well into the loud layer (67+).
    "pizzicato_strings": [(0, 1.0), (30, 1.0), (40, 1.0), (50, 1.0), (60, 0.97),
                          (70, 1.0), (80, 1.0), (90, 1.0), (100, 1.0),
                          (110, 1.0), (120, 1.0), (127, 1.0)],
}


def velocity_mult(instrument_name: str, vol: int) -> float:
    """Scale a note's velocity for an instrument at score expression ``vol``.

    Returns 1.0 (no change) for unmapped instruments. Interpolated linearly in
    vol, so crescendo/diminuendo ramps glide between the table's points.
    """
    name = (instrument_name or "").strip().lower().replace(" ", "_")
    pts = LEVEL_VELOCITY.get(name)
    if not pts:
        return 1.0
    if vol <= pts[0][0]:
        m = pts[0][1]
    elif vol >= pts[-1][0]:
        m = pts[-1][1]
    else:
        m = pts[0][1]
        for (v0, m0), (v1, m1) in zip(pts, pts[1:]):
            if v0 <= vol <= v1:
                f = (vol - v0) / (v1 - v0) if v1 > v0 else 0.0
                m = m0 + (m1 - m0) * f
                break
    return m
