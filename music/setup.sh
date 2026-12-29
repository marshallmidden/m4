#!/usr/bin/env bash
# setup.sh -- install the music pipeline's missing pieces on a fresh clone.
#
# The repo does NOT vendor the third-party sample libraries or the hand-built
# audio tools; this script checks what is present, fetches what can be fetched,
# and documents the source builds. None of it runs unless you pass a --fetch
# flag; the default is a read-only check.
#
#   ./setup.sh              check only (report what's missing, exit 1 if any)
#   ./setup.sh --check      same as above (also useful via `make setup`)
#   ./setup.sh --all        fetch VPO library + GeneralUser.sf2 + sfizz + effects, then check
#   ./setup.sh --vpo        download VPO wave files (616MB) + standard scripts
#   ./setup.sh --sf2        get GeneralUser.sf2 (git clone of the release)
#   ./setup.sh --sfizz      put sfizz_render + libsfizz into ~/bin (macOS)
#   ./setup.sh --effects    get CC0 one-shot effect samples (1812 canon, church bells)
#   ./setup.sh --notes      print build recipes for the hand-built tools
#
# Non-destructive: fetches write only to music/music/sfz/library/ and ~/bin,
# and never overwrite an existing file unless --force is given.

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# AGENTS.md pipeline root is one level up from this file only if the script
# lives in music/music; here it lives at music/, so:
PIPELINE_DIR="$SCRIPT_DIR"                       # music/
SFZ_DIR="$PIPELINE_DIR/music/sfz"                # music/music/sfz
VPO_PARENT="$SFZ_DIR/library/VPO"                # target: .../library/VPO/
VPO_DEST="$VPO_PARENT/Virtual-Playing-Orchestra3"
EFFECTS_DIR="$SFZ_DIR/library/EFFECTS"           # one-shot samples (canon)
GONG_SFZ="$VPO_DEST/libs/Other/gong.sfz"         # full-key wrapper over VPO3 VSCO2-CE gong hits

BINDIR="${BINDIR:-$HOME/bin}"
GENERALUSER_DIR="${GENERALUSER_DIR:-}"
GONG_SF2="${GONG_SF2:-$HOME/src/roland_orchestral_rhythm.sf2}"
GONG_SF2_PAGE="https://www.polyphone.io/en/soundfonts/unpitched-percussion/311-roland-orchestral-rhythm"
if [ -z "$GENERALUSER_DIR" ]; then
    if [ "$(uname -s)" = "Darwin" ]; then
        GENERALUSER_DIR="$HOME/src/GeneralUser"
    else
        GENERALUSER_DIR="$HOME/src/GeneralUser_GS"
    fi
fi

FORCE=0
while [ "$#" -gt 0 ]; do
    case "$1" in
        --all) DO_VPO=1; DO_SF2=1; DO_SFIZZ=1; DO_EFFECTS=1; DO_GONG=1; CHECK_AFTER=1 ;;
        --gong) DO_GONG=1 ;;
        --vpo) DO_VPO=1 ;;
        --sf2) DO_SF2=1 ;;
        --sfizz) DO_SFIZZ=1 ;;
        --effects) DO_EFFECTS=1 ;;
        --notes) DO_NOTES=1 ;;
        --check) DO_CHECK=1 ;;
        --force) FORCE=1 ;;
        -h|--help) sed -n '2,18p' "$0"; exit 0 ;;
        *) echo "setup.sh: unknown option: $1 (try --help)"; exit 2 ;;
    esac
    shift
done

OS="$(uname -s)"

# --------------------------------------------------------------------------
say_head()  { printf '\n== %s\n' "$*"; }
say_ok()    { printf '   OK       %s\n' "$*"; }
say_miss()  { printf '   MISSING  %s\n' "$*"; }
say_info()  { printf '   info     %s\n' "$*"; }

tool_ok() {
    # Consider a tool present if it is on PATH anywhere OR in $BINDIR.
    command -v "$1" >/dev/null 2>&1 || [ -x "$BINDIR/$1" ]
}

has_dir()  { [ -d "$1" ]; }
has_file() { [ -r "$1" ]; }

# --------------------------------------------------------------------------
check() {
    say_head "Required system tools"
    for t in gcc make python3 git curl unzip tar; do
        if command -v "$t" >/dev/null 2>&1; then say_ok "$t"; else say_miss "$t"; fi
    done

    say_head "Audio/video tools (looked in PATH and $BINDIR)"
    for t in fluidsynth ffmpeg ffprobe sfizz_render csvmidi abcm2ps ps2pdf; do
        if tool_ok "$t"; then say_ok "$t"; else say_miss "$t"; fi
    done

    say_head "Sample libraries"
    if has_file "$GENERALUSER_DIR/GeneralUser.sf2"; then
        say_ok "GeneralUser.sf2 ($GENERALUSER_DIR/GeneralUser.sf2)"
    else
        say_miss "GeneralUser.sf2 -> $GENERALUSER_DIR/GeneralUser.sf2"
    fi

    if has_file "$GONG_SF2"; then
        say_ok "roland_orchestral_rhythm.sf2 ($GONG_SF2)"
    else
        say_miss "roland_orchestral_rhythm.sf2 -> $GONG_SF2  (run ./setup.sh --gong)"
    fi

    if has_file "$GONG_SFZ"; then
        say_ok "VPO gong wrapper ($GONG_SFZ)"
    else
        say_miss "VPO gong wrapper -> $GONG_SFZ  (run ./setup.sh --gong)"
    fi

    if has_dir "$VPO_DEST" && has_dir "$VPO_DEST/libs" && has_dir "$VPO_DEST/Strings"; then
        say_ok "VPO library ($VPO_DEST)"
    else
        say_miss "VPO library -> $VPO_DEST  (needs wave files + scripts unzipped merge)"
    fi

    if has_file "$EFFECTS_DIR/canon.wav" && has_file "$EFFECTS_DIR/church-bells.wav"; then
        say_ok "1812 one-shots: $EFFECTS_DIR/canon.wav, church-bells.wav"
    else
        say_miss "one-shot effects -> $EFFECTS_DIR/  (canon.wav + church-bells.wav needed for t/e SFZ mixes)"
    fi

    say_head "YouTube upload (only needed for ./youtube-upload / make mp4 upload)"
    if [ -r "$HOME/.config/youtube/client_secrets.json" ]; then
        say_ok "OAuth client_secrets.json present"
    else
        say_info "OAuth client_secrets.json not found -- uploads will need it"
    fi

    if [ "${1:-}" = "exit1" ]; then
        missing=0
        for t in gcc make python3 git curl unzip tar fluidsynth ffmpeg ffprobe sfizz_render csvmidi abcm2ps ps2pdf; do
            tool_ok "$t" || missing=$((missing+1)); 
        done
        has_file "$GENERALUSER_DIR/GeneralUser.sf2" || missing=$((missing+1))
        has_dir "$VPO_DEST/libs" || missing=$((missing+1))
        has_file "$EFFECTS_DIR/canon.wav" || missing=$((missing+1))
        has_file "$EFFECTS_DIR/church-bells.wav" || missing=$((missing+1))
	has_file "$GONG_SFZ" || missing=$((missing+1))
	has_file "$GONG_SF2" || missing=$((missing+1))
        printf '\n%d missing component(s). Run ./setup.sh --all (or --notes for tool recipes).\n' "$missing"
        if [ "$missing" -gt 0 ]; then exit 1; fi
    fi
    return 0
}

# --------------------------------------------------------------------------
# sfizz_render: build from source at the known-good commit. The 1.2.3 release
# tarball carries a stale Jan-2024 CI binary that predates the "Ensure that
# voices are cleaned up before being force-reused" fix (1.2.3 tag) and can hang
# forever on dense per-pitch note streams (reproduced on b/09). Pin to the
# post-fix HEAD (f5c6e29, 1.2.4-dev) and build a static, copy-able binary.
SFIZZ_SRC_URL="https://github.com/sfztools/sfizz"
SFIZZ_SRC_COMMIT="f5c6e29"
fetch_sfizz() {
    # numpy needed by "waveform" display on mp4's.
    /usr/local/bin/python3 -m pip install "numpy<2"
    say_head "Building sfizz_render from source (git $SFIZZ_SRC_COMMIT)"
    if tool_ok sfizz_render && [ "$FORCE" -eq 0 ]; then
        say_ok "sfizz_render already available; skip (--force to re-fetch)"
        return 0
    fi
    for t in git cmake g++ make; do
        if ! command -v "$t" >/dev/null 2>&1; then
            say_info "Missing build tool: $t. Cannot build sfizz from source."
            return 1
        fi
    done
    tmp="/Users/m4/Desktop/saved-m4-stuff/src"
    git clone --recursive "$SFIZZ_SRC_URL" "$tmp/sfizz" >/dev/null 2>&1 \
        || { echo "  FAILED to clone sfizz (network/ GitHub?)."; rm -rf "$tmp"; return 1; }
    git -C "$tmp/sfizz" checkout "$SFIZZ_SRC_COMMIT" >/dev/null 2>&1 \
        || { echo "  FAILED to checkout $SFIZZ_SRC_COMMIT."; rm -rf "$tmp"; return 1; }
    if ! cmake -S "$tmp/sfizz" -B "$tmp/build" -DCMAKE_BUILD_TYPE=Release \
          -DBUILD_SHARED_LIBS=OFF -DCMAKE_CXX_FLAGS="-Wno-missing-template-arg-list-after-template-kw" \
          >"$tmp/cmake.log" 2>&1; then
        echo "  FAILED cmake configure (see $tmp/cmake.log)"; rm -rf "$tmp"; return 1
    fi
    if ! cmake --build "$tmp/build" --target sfizz_render -j"$(sysctl -n hw.ncpu 2>/dev/null || echo 4)" \
          >"$tmp/build.log" 2>&1; then
        echo "  FAILED cmake build (see $tmp/build.log)"; rm -rf "$tmp"; return 1
    fi
    mkdir -p "$BINDIR"
    cp "$tmp/build/library/bin/sfizz_render" "$BINDIR/sfizz_render"
    chmod +x "$BINDIR/sfizz_render"
    say_ok "installed $BINDIR/sfizz_render (verify: $BINDIR/sfizz_render --help)"
}

# --------------------------------------------------------------------------
fetch_vpo() {
    say_head "Fetching VPO library (wave files 616MB + standard scripts)"
    if has_dir "$VPO_DEST/libs" && [ "$FORCE" -eq 0 ]; then
        say_ok "VPO already installed at $VPO_DEST; skip (--force to refetch)"
        return 0
    fi
    mkdir -p "$VPO_PARENT"
    tmp="$(mktemp -d)"
    WAVE="https://archive.org/download/virtual-playing-orchestra-3-2-wave-files/Virtual-Playing-Orchestra3-2-wave-files.zip"
    SCRIPTS="https://virtualplaying.com/vp-downloads/Virtual-Playing-Orchestra3-3-standard-scripts.zip"
    echo "  [1/2] wave files (616MB): $WAVE"
    curl -fL --max-time 3600 "$WAVE" -o "$tmp/vpo-wave.zip" || { echo "  FAILED wave download"; rm -rf "$tmp"; return 1; }
    echo "  [2/2] standard scripts: $SCRIPTS"
    curl -fL --max-time 300 "$SCRIPTS" -o "$tmp/vpo-scripts.zip" || { echo "  FAILED scripts download"; rm -rf "$tmp"; return 1; }
    echo "  unzipping into $VPO_PARENT/ (merge, overwrite yes)"
    unzip -q -o "$tmp/vpo-wave.zip"    -d "$VPO_PARENT" || { echo "  FAILED unzip wave"; rm -rf "$tmp"; return 1; }
    unzip -q -o "$tmp/vpo-scripts.zip" -d "$VPO_PARENT" || { echo "  FAILED unzip scripts"; rm -rf "$tmp"; return 1; }
    rm -rf "$tmp"
    if has_dir "$VPO_DEST/Strings" && has_dir "$VPO_DEST/libs"; then
        say_ok "VPO installed at $VPO_DEST"
    else
        say_miss "unzip did not produce $VPO_DEST/{Strings,libs} -- check zip layout"
        return 1
    fi
}

# --------------------------------------------------------------------------
fetch_sf2() {
    say_head "Fetching GeneralUser.sf2 (v1.47.1)"
    if has_file "$GENERALUSER_DIR/GeneralUser.sf2" && [ "$FORCE" -eq 0 ]; then
        say_ok "GeneralUser.sf2 already at $GENERALUSER_DIR; skip (--force to reclone)"
        return 0
    fi
    mkdir -p "$(dirname "$GENERALUSER_DIR")"
    if has_dir "$GENERALUSER_DIR"; then
        say_info "re-cloning over existing dir (this is destructive -- use --force if intended)"
        [ "$FORCE" -eq 1 ] || { say_info "aborting; pass --force to overwrite"; return 1; }
        rm -rf "$GENERALUSER_DIR"
    fi
    echo "  git clone https://github.com/ad-si/GeneralUser.git -> $GENERALUSER_DIR"
    git clone --depth 1 https://github.com/ad-si/GeneralUser.git "$GENERALUSER_DIR" || return 1
    if has_file "$GENERALUSER_DIR/GeneralUser.sf2"; then
        say_ok "GeneralUser.sf2 installed at $GENERALUSER_DIR/GeneralUser.sf2"
    else
        say_miss "clone succeeded but no GeneralUser.sf2 found in repo"
        return 1
    fi
}

# --------------------------------------------------------------------------
# Freesound CDN previews (HQ MP3) -> converted to 48kHz stereo WAV. All CC0.
# Sound IDs / credits recorded in the source comments; the full-length originals
# require a Freesound login, hence the public CDN preview.
EFFECTS_SOURCES="
canon|https://cdn.freesound.org/previews/187/187767_71257-hq.mp3|Freesound 187767 \"Cannon Shot\" by qubodup (CC0 / public domain; US-government-source filming, author asks only for a link credit)
church-bells|https://cdn.freesound.org/previews/425/425172_8323418-hq.mp3|Freesound 425172 \"Church bell.wav\" by Audeption (CC0; \"credits to me are desirable but not required\")
"

fetch_effects() {
    say_head "Fetching CC0 one-shot effect samples (1812 canon + church bells)"
    missing=0
    mkdir -p "$EFFECTS_DIR"
    while IFS='|' read -r name url credit; do
        [ -n "$name" ] || continue
        out="$EFFECTS_DIR/$name.wav"
        if has_file "$out" && [ "$FORCE" -eq 0 ]; then
            say_ok "$name.wav already at $EFFECTS_DIR; skip (--force to refetch)"
            continue
        fi
        tmp="$(mktemp -d)"
        echo "  $url"
        if ! curl -fL --max-time 300 "$url" -o "$tmp/$name.mp3"; then
            echo "  FAILED $name download"; rm -rf "$tmp"; missing=1; continue
        fi
        if ! ffmpeg -y -loglevel error -i "$tmp/$name.mp3" -ac 2 -ar 48000 "$out"; then
            echo "  FAILED ffmpeg re-encode for $name"; rm -rf "$tmp"; missing=1; continue
        fi
        rm -rf "$tmp"
        say_ok "installed $out ($credit)"
    done <<< "$EFFECTS_SOURCES"
    # Fix canon - chatter at end of waveform.
    cp $EFFECTS_DIR/canon.wav $EFFECTS_DIR/canon.wav.original
    ffmpeg -y -i $EFFECTS_DIR/canon.wav.original -af "atrim=0:2.8,afade=t=out:st=2.2:d=0.6" $EFFECTS_DIR/canon.wav

    if [ "$missing" -gt 0 ]; then return 1; fi
}

# --------------------------------------------------------------------------
fetch_gong() {
    say_head "Checking roland_orchestral_rhythm.sf2 ($GONG_SF2)"
    if has_file "$GONG_SF2" && [ "$FORCE" -eq 0 ]; then
        say_ok "roland_orchestral_rhythm.sf2 already at $GONG_SF2; skip (--force to refetch)"
    else
        mkdir -p "$(dirname "$GONG_SF2")"
        tmp="$(mktemp -d)"
        dl_url="$(curl -fsSL --max-time 30 "$GONG_SF2_PAGE" \
            | grep -oE 'https?://[^"'\'']+roland_orchestral_rhythm\.sf2[^"'\'']*' \
            | head -n 1)"
        if [ -n "$dl_url" ] && curl -fL --max-time 300 "$dl_url" -o "$tmp/roland.sf2" \
           && [ "$(head -c 4 "$tmp/roland.sf2" 2>/dev/null)" = "RIFF" ]; then
            mv -f "$tmp/roland.sf2" "$GONG_SF2"
            say_ok "downloaded $GONG_SF2"
        else
            say_miss "could not auto-fetch roland_orchestral_rhythm.sf2; download it from:"
            say_info "$GONG_SF2_PAGE"
            say_info "and save to $GONG_SF2"
            rm -rf "$tmp"
            return 1
        fi
        rm -rf "$tmp"
    fi

    say_head "Creating VPO gong SFZ wrapper ($GONG_SFZ)"
    if has_file "$GONG_SFZ" && [ "$FORCE" -eq 0 ]; then
        say_ok "gong.sfz already at $GONG_SFZ; skip (--force to overwrite)"
        return 0
    fi
    if ! has_file "$VPO_DEST/libs/Other/Samples/Percussion/VSCO2-CE/gongHit_f-PB.wav"; then
        say_miss "VPO3 gong samples missing under $VPO_DEST -- run ./setup.sh --vpo first"
        return 1
    fi
    mkdir -p "$(dirname "$GONG_SFZ")"
    cat > "$GONG_SFZ" <<'SFZ'
// ----------- gong (full-key wrapper for imscomp 3d notes) -----------
<region>
sample=Samples/Percussion/VSCO2-CE/gongHit_f-PB.wav
lokey=0
hikey=127
pitch_keycenter=62
xfout_lovel=54
xfout_hivel=104
ampeg_release=6
volume=8

<region>
sample=Samples/Percussion/VSCO2-CE/gongHit_fff-PB.wav
lokey=0
hikey=127
pitch_keycenter=62
xfin_lovel=54
xfin_hivel=104
ampeg_release=6
volume=7
SFZ
    say_ok "wrote $GONG_SFZ"
}

# --------------------------------------------------------------------------
print_notes() {
    cat <<'NOTES'

Hand-built binaries (in ~/bin) -- not fetchable as releases; build recipes:

fluidsynth (patched stdin renderer, REQUIRED for make mp4):
	sudo port install libsndfile
	cd /Users/m4/src/fluidsynth.m4-editing
	mkdir -p build-x86_64
    #-OLD- build:   cmake -S . -B build2 -DBUILD_SHARED_LIBS=OFF
	cmake -S . -B build-x86_64 -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=x86_64 -DCMAKE_PREFIX_PATH=/opt/local -Denable-libsndfile=ON
	cmake --build build-x86_64 -j "$(sysctl -n hw.ncpu)"
	install -m 755 build-x86_64/src/fluidsynth "$HOME/bin/fluidsynth"
	find . -name GeneralUser.sf2
	sudo mkdir -p /usr/local/share/soundfonts
	sudo ln -sf "/Users/m4/LEARNING/src/GeneralUser_GS/GeneralUser_GS.sf2" /usr/local/share/soundfonts/default.sf2
    patch notes: music/DEVIN-2026-03-23.md; golang: fluid_cmd_handler_set_renderer().
    stock fluidsynth fails ("No midi file specified!") -- the m4 build is required.

ffmpeg & ffprobe (source-built 9.0.1 with text-rendering filters):
	git clone -b n9.0.1 --depth 1 https://git.ffmpeg.org/ffmpeg.git ffmpeg
	cd ffmpeg
	export PKG_CONFIG_PATH="/opt/local/lib/pkgconfig:/opt/local/share/pkgconfig"
	sudo port install pkgconfig nasm yasm x264 x265 libvpx lame libopus libass freetype harfbuzz fontconfig
	./configure --prefix="$HOME" --extra-cflags="-I/opt/local/include" --extra-ldflags="-L/opt/local/lib" --extra-libs="-lpthread -lm -lz" --enable-gpl --enable-version3 --enable-nonfree --cc=clang --enable-videotoolbox --enable-audiotoolbox --enable-libx264 --enable-libx265 --enable-libvpx --enable-libmp3lame --enable-libopus --enable-libass --enable-libfreetype --enable-libharfbuzz --enable-fontconfig --disable-doc --disable-htmlpages --disable-manpages --disable-debug
	make -j"$(sysctl -n hw.ncpu)"
	make install
	which -a ffmpeg ffprobe
	ffmpeg -hide_banner -filters | grep -E ' (ass|drawtext|subtitles) '
    #-OLD- /tmp/ffmpeg-9.0.1 built with:
    #-OLD-   --enable-libass --enable-libfreetype --enable-libharfbuzz
    #-OLD-   --enable-fontconfig --enable-libx264 (plus x265/vpx/mp3lame/opus/
    #-OLD-    videotoolbox/audiotoolbox)
    notes: brew ffmpeg build has NO ass/drawtext/subtitles filters, so gcs2youtube's
           ASS overlay fails -- the custom build is required.

sfizz_render (handled by ./setup.sh--sfizz on macOS; Linux needs source build):
    see music/SFZ.md / sfztools docs. CLI: sfizz_render --sfz X.sfz
      --midi in.mid --wav out.wav. The VPO .sfz scripts are machine-independent.

ps2pdf / gs (ghostscript 10.07.1 via brew):
    the repo tools call ps2pdf; on macOS brew's ghostscript ships ps2pdf, which
    is symlinked/copied into ~/bin so `make pdf` works without /opt/homebrew/bin.

csvmidi / abcmidi (MIDI converters):
    built from the in-repo source trees music/abcmidi-m4-64 or from the
    standard abcmidi distro; the m4 builds live at ~/bin/csvmidi.
	cd /Users/m4/LEARNING/src/github.com/m4/music/csvmidi-m4-64
	make clean
	make -j 4
	make install

abcm2ps (ABC music format to postscript - display music)
	cd /Users/m4/LEARNING/src/github.com/m4/music/abcm2ps
	./AAA.run	# Modified "configure" file.
	make -j 4
	make install

YouTube upload credential:
    put the OAuth2 client JSON at ~/.config/youtube/client_secrets.json
    (see ./youtube-upload --help).
NOTES
}

# --------------------------------------------------------------------------
if [ -n "${DO_NOTES:-}" ]; then print_notes; fi
action=0
if [ -n "${DO_SFIZZ:-}" ]; then fetch_sfizz; action=1; fi
if [ -n "${DO_VPO:-}" ]; then fetch_vpo; action=1; fi
if [ -n "${DO_SF2:-}" ]; then fetch_sf2; action=1; fi
if [ -n "${DO_EFFECTS:-}" ]; then fetch_effects; action=1; fi
if [ -n "${DO_GONG:-}" ]; then fetch_gong; action=1; fi
if [ "$action" -eq 0 ] || [ -n "${DO_CHECK:-}" ] || [ -n "${CHECK_AFTER:-}" ]; then
    if [ "$action" -gt 0 ]; then
        check
    else
        check exit1
    fi

fi
