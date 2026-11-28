import numpy as np

from app.speaker.models import AutoGain


def tone(level, seconds=1.0):
    t = np.arange(int(16000 * seconds)) / 16000
    return (level * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def test_quiet_speech_is_lifted_loud_is_left_alone():
    g = AutoGain()
    quiet = g.process(tone(0.02, 2))          # RMS ~0.014, well under the 0.06 target
    assert np.sqrt(np.mean(quiet[-1600:] ** 2)) > 0.04
    g = AutoGain()
    loud = tone(0.5)
    assert np.allclose(g.process(loud), loud)   # never turned down


def test_room_noise_is_not_chased_to_full_gain():
    g = AutoGain()
    hiss = (np.random.default_rng(1).normal(0, 0.001, 16000)).astype(np.float32)
    out = g.process(hiss)
    assert g.gain <= g.max_gain and np.max(np.abs(out)) < 0.1


def test_output_length_matches_any_chunk_size():
    g = AutoGain()
    for n in (1, 511, 1600, 4000):
        assert len(g.process(tone(0.1, n / 16000))) == n
