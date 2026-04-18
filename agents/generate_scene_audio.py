"""
The Fairview Archives — Scene Audio Generator
Usage: python generate_scene_audio.py <story_folder> <audio_output_folder>

Reads scene_audio_config.json from <story_folder>, synthesizes ambient horror
audio loops for each media_scene_id, saves as WAV files.

Dependencies: numpy, scipy (+ wave from stdlib)
"""

import sys
import os
import json
import wave
import struct
import numpy as np
from scipy.signal import butter, lfilter, sawtooth
from scipy.ndimage import uniform_filter1d


# ──────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────
SAMPLE_RATE = 44100
BIT_DEPTH = 16
CHANNELS = 2  # Stereo


def normalize(signal: np.ndarray, peak: float = 0.95) -> np.ndarray:
    """Normalize signal to peak amplitude."""
    mx = np.max(np.abs(signal))
    if mx > 0:
        signal = signal * (peak / mx)
    return signal


def fade_loop(signal: np.ndarray, fade_ms: int = 500) -> np.ndarray:
    """Apply crossfade at start/end for seamless looping."""
    fade_samples = int(SAMPLE_RATE * fade_ms / 1000)
    fade_samples = min(fade_samples, len(signal) // 4)
    fade_in = np.linspace(0, 1, fade_samples)
    fade_out = np.linspace(1, 0, fade_samples)
    signal[:fade_samples] *= fade_in
    signal[-fade_samples:] *= fade_out
    return signal


def butter_filter(data, cutoff, fs, btype='low', order=4):
    """Apply a Butterworth filter."""
    nyq = 0.5 * fs
    if isinstance(cutoff, (list, tuple)):
        normal_cutoff = [c / nyq for c in cutoff]
    else:
        normal_cutoff = cutoff / nyq
    b, a = butter(order, normal_cutoff, btype=btype)
    return lfilter(b, a, data)


def make_stereo(left: np.ndarray, right: np.ndarray = None, width: float = 0.3) -> np.ndarray:
    """Create stereo signal. If right is None, derive from left with slight offset."""
    if right is None:
        # Subtle stereo widening via phase offset
        offset = int(SAMPLE_RATE * 0.008 * width)  # 0-8ms delay
        right = np.roll(left, offset)
    return np.column_stack([left, right])


# ──────────────────────────────────────────────
# Sound Generators
# ──────────────────────────────────────────────

def gen_silence(duration: float) -> np.ndarray:
    return np.zeros(int(SAMPLE_RATE * duration))


def gen_sine(freq: float, duration: float, amplitude: float = 1.0, vibrato_hz: float = 0, vibrato_depth: float = 0) -> np.ndarray:
    """Generate sine wave with optional vibrato."""
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    phase = 2 * np.pi * freq * t
    if vibrato_hz > 0 and vibrato_depth > 0:
        phase += vibrato_depth * np.sin(2 * np.pi * vibrato_hz * t)
    return amplitude * np.sin(phase)


def gen_drone(base_freq: float, duration: float, amplitude: float = 0.5, harmonics: list = None) -> np.ndarray:
    """Low-frequency drone with harmonics. Core dread sound."""
    if harmonics is None:
        harmonics = [(1.0, 1.0), (2.0, 0.4), (3.0, 0.15), (5.0, 0.08)]
    signal = np.zeros(int(SAMPLE_RATE * duration))
    for mult, amp in harmonics:
        signal += gen_sine(base_freq * mult, duration, amplitude * amp,
                           vibrato_hz=0.15, vibrato_depth=0.3)
    return signal


def gen_heartbeat(bpm: float, duration: float, amplitude: float = 0.7, thump_character: str = "normal") -> np.ndarray:
    """Synthesize heartbeat: dual-pulse (lub-dub) pattern."""
    signal = np.zeros(int(SAMPLE_RATE * duration))
    beat_interval = 60.0 / bpm
    t_beat = np.linspace(0, 0.12, int(SAMPLE_RATE * 0.12), endpoint=False)

    # Lub (lower, stronger)
    lub = np.sin(2 * np.pi * 55 * t_beat) * np.exp(-t_beat * 35)
    # Dub (higher, softer)
    dub = np.sin(2 * np.pi * 75 * t_beat) * np.exp(-t_beat * 45) * 0.6

    if thump_character == "distorted":
        lub += 0.3 * np.sin(2 * np.pi * 30 * t_beat) * np.exp(-t_beat * 20)
        lub = np.clip(lub * 1.5, -1, 1)

    current = 0.0
    while current < duration:
        idx = int(current * SAMPLE_RATE)
        lub_end = min(idx + len(lub), len(signal))
        signal[idx:lub_end] += amplitude * lub[:lub_end - idx]

        dub_idx = idx + int(0.15 * SAMPLE_RATE)
        dub_end = min(dub_idx + len(dub), len(signal))
        if dub_idx < len(signal):
            signal[dub_idx:dub_end] += amplitude * dub[:dub_end - dub_idx]

        current += beat_interval

    return signal


def gen_breathing(duration: float, amplitude: float = 0.4, rate_per_min: float = 16, character: str = "calm") -> np.ndarray:
    """Synthesize breathing: filtered noise shaped by inhale/exhale envelope."""
    n_samples = int(SAMPLE_RATE * duration)
    noise = np.random.randn(n_samples) * 0.5

    # Bandpass for breath texture
    if character == "calm":
        filtered = butter_filter(noise, [200, 1200], SAMPLE_RATE, btype='band')
    elif character == "heavy":
        filtered = butter_filter(noise, [100, 2000], SAMPLE_RATE, btype='band')
    elif character == "wet":
        filtered = butter_filter(noise, [80, 2500], SAMPLE_RATE, btype='band')
        # Add crackle
        crackle = np.random.randn(n_samples) * 0.1
        crackle = butter_filter(crackle, [2000, 6000], SAMPLE_RATE, btype='band')
        filtered += crackle
    else:
        filtered = butter_filter(noise, [150, 1500], SAMPLE_RATE, btype='band')

    # Create breath cycle envelope
    cycle_duration = 60.0 / rate_per_min
    cycle_samples = int(SAMPLE_RATE * cycle_duration)
    t_cycle = np.linspace(0, 2 * np.pi, cycle_samples, endpoint=False)
    # Inhale (faster rise) + exhale (slower fall)
    sin_vals = np.sin(t_cycle)
    abs_sin = np.abs(sin_vals)
    envelope_cycle = np.where(t_cycle < np.pi,
                              abs_sin ** 0.7,
                              abs_sin ** 0.5 * 0.8)
    envelope_cycle = np.nan_to_num(envelope_cycle, nan=0.0)

    # Tile envelope to fill duration
    repeats = int(np.ceil(n_samples / cycle_samples))
    envelope = np.tile(envelope_cycle, repeats)[:n_samples]

    signal = filtered * envelope * amplitude
    return signal


def gen_fluorescent_hum(duration: float, amplitude: float = 0.15, flicker: bool = False) -> np.ndarray:
    """60Hz electrical hum with harmonics, optional flicker."""
    signal = gen_sine(60, duration, amplitude * 0.6)
    signal += gen_sine(120, duration, amplitude * 0.8)  # 2nd harmonic dominant
    signal += gen_sine(180, duration, amplitude * 0.3)
    signal += gen_sine(240, duration, amplitude * 0.15)

    if flicker:
        t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
        flicker_env = 1.0 - 0.4 * np.sin(2 * np.pi * 0.3 * t) * np.sin(2 * np.pi * 2.7 * t)
        signal *= flicker_env

    return signal


def gen_static(duration: float, amplitude: float = 0.3, character: str = "white") -> np.ndarray:
    """Generate static / interference noise."""
    n_samples = int(SAMPLE_RATE * duration)
    noise = np.random.randn(n_samples)

    if character == "white":
        signal = noise * amplitude
    elif character == "digital":
        # Bitcrushed feel
        signal = noise * amplitude
        crush = 8
        signal = np.round(signal * crush) / crush
    elif character == "crackle":
        signal = noise * amplitude * 0.5
        # Random pops
        pops = np.random.random(n_samples) > 0.998
        signal[pops] = amplitude * np.random.choice([-1, 1], size=np.sum(pops))
    else:
        signal = noise * amplitude

    return signal


def gen_scraping(duration: float, amplitude: float = 0.3) -> np.ndarray:
    """Metallic scraping texture."""
    n_samples = int(SAMPLE_RATE * duration)
    noise = np.random.randn(n_samples)
    # Narrow bandpass for metallic character
    filtered = butter_filter(noise, [800, 3500], SAMPLE_RATE, btype='band')
    # Amplitude modulation for scraping rhythm
    t = np.linspace(0, duration, n_samples, endpoint=False)
    mod = 0.5 + 0.5 * sawtooth(2 * np.pi * 0.4 * t, width=0.3)
    return filtered * mod * amplitude


def gen_infrasound_18hz(duration: float, amplitude: float = 0.6) -> np.ndarray:
    """The Fairview 18Hz resonance Easter egg."""
    signal = gen_sine(18, duration, amplitude, vibrato_hz=0.05, vibrato_depth=0.2)
    # Add sub-harmonics
    signal += gen_sine(9, duration, amplitude * 0.3)
    signal += gen_sine(36, duration, amplitude * 0.15)
    return signal


def gen_digital_glitch(duration: float, amplitude: float = 0.4, density: float = 0.5) -> np.ndarray:
    """Digital glitch bursts — short noise spikes with silence between."""
    n_samples = int(SAMPLE_RATE * duration)
    signal = np.zeros(n_samples)
    glitch_count = int(duration * 3 * density)

    for _ in range(glitch_count):
        pos = np.random.randint(0, n_samples - SAMPLE_RATE // 10)
        length = np.random.randint(SAMPLE_RATE // 100, SAMPLE_RATE // 10)
        end = min(pos + length, n_samples)
        glitch = np.random.randn(end - pos) * amplitude
        glitch = np.clip(glitch * 2, -amplitude, amplitude)
        signal[pos:end] += glitch

    return signal


def gen_reverse_reverb(base_signal: np.ndarray, amount: float = 0.3) -> np.ndarray:
    """Add eerie reverse reverb tail."""
    reversed_sig = base_signal[::-1]
    # Simple decay
    decay = np.exp(-np.linspace(0, 4, len(reversed_sig)))
    tail = reversed_sig * decay * amount
    return base_signal + tail[::-1]


# ──────────────────────────────────────────────
# Scene Composer
# ──────────────────────────────────────────────

def compose_scene(config: dict) -> np.ndarray:
    """Compose a scene's audio from its config layers."""
    duration = config.get("duration", 8.0)
    layers = config.get("layers", [])
    master_volume = config.get("master_volume", 0.8)

    mixed = np.zeros(int(SAMPLE_RATE * duration))

    for layer in layers:
        ltype = layer["type"]
        vol = layer.get("volume", 0.5)
        params = {k: v for k, v in layer.items() if k not in ("type", "volume")}
        params["duration"] = duration

        generators = {
            "drone": gen_drone,
            "heartbeat": gen_heartbeat,
            "breathing": gen_breathing,
            "fluorescent_hum": gen_fluorescent_hum,
            "static": gen_static,
            "scraping": gen_scraping,
            "infrasound_18hz": gen_infrasound_18hz,
            "digital_glitch": gen_digital_glitch,
            "silence": gen_silence,
        }

        if ltype in generators:
            gen_func = generators[ltype]
            # Filter params to only what the function accepts
            import inspect
            valid_params = inspect.signature(gen_func).parameters
            filtered_params = {k: v for k, v in params.items() if k in valid_params}
            sig = gen_func(**filtered_params)
            sig *= vol
            # Mix into main (handle length mismatch)
            min_len = min(len(mixed), len(sig))
            mixed[:min_len] += sig[:min_len]

    mixed = normalize(mixed, peak=master_volume)
    mixed = fade_loop(mixed, fade_ms=800)

    # Create stereo
    stereo = make_stereo(mixed, width=0.4)
    return stereo


# ──────────────────────────────────────────────
# WAV Writer
# ──────────────────────────────────────────────

def write_wav(filepath: str, stereo_signal: np.ndarray):
    """Write stereo float signal to 16-bit WAV."""
    signal = np.nan_to_num(stereo_signal, nan=0.0)
    signal = np.clip(signal, -1.0, 1.0)
    int_signal = (signal * 32767).astype(np.int16)

    with wave.open(filepath, 'w') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(int_signal.tobytes())


# ──────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────

def main():
    if len(sys.argv) < 3:
        print("Usage: python generate_scene_audio.py <story_folder> <audio_output_folder>")
        sys.exit(1)

    story_folder = sys.argv[1]
    output_folder = sys.argv[2]

    config_path = os.path.join(story_folder, "scene_audio_config.json")
    if not os.path.exists(config_path):
        print(f"ERROR: {config_path} not found. Generate audio config first.")
        sys.exit(1)

    with open(config_path, "r", encoding="utf-8") as f:
        scene_configs = json.load(f)

    os.makedirs(output_folder, exist_ok=True)

    total = len(scene_configs)
    print(f"\n{'='*60}")
    print(f"  Fairview Archives — Scene Audio Generator")
    print(f"  Story: {story_folder}")
    print(f"  Output: {output_folder}")
    print(f"  Scenes to generate: {total}")
    print(f"{'='*60}\n")

    for i, scene in enumerate(scene_configs, 1):
        scene_id = scene["media_scene_id"]
        print(f"[{i}/{total}] Synthesizing {scene_id} ({scene.get('mood', 'unknown mood')})...")

        stereo = compose_scene(scene)

        filepath = os.path.join(output_folder, f"{scene_id}.wav")
        write_wav(filepath, stereo)

        file_kb = os.path.getsize(filepath) / 1024
        duration = scene.get("duration", 8.0)
        layer_names = [l["type"] for l in scene.get("layers", [])]
        print(f"  Saved: {filepath} ({file_kb:.0f}KB, {duration}s, layers: {', '.join(layer_names)})")

    print(f"\n{'='*60}")
    print(f"  DONE: {total}/{total} audio files generated")
    print(f"  Output folder: {output_folder}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
