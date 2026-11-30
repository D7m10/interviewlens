import numpy as np
import soundfile as sf

from app.pipeline.vad import energy_vad, load_wav, pauses_from_words, pauses_in_range, silence_before_answer

SR = 16000


def _tone(sec, freq=220.0, amp=0.3):
    t = np.arange(int(sec * SR)) / SR
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _silence(sec):
    return (np.random.default_rng(0).normal(0, 0.001, int(sec * SR))).astype(np.float32)


def test_energy_vad_on_synthetic_wav(tmp_path):
    # question 0–2 s, silence 2–5 s (3 s before reply), answer 5–8 s with a 1 s pause at 6.5–7.5
    audio = np.concatenate([_tone(2), _silence(3), _tone(1.5, 180), _silence(1.0), _tone(0.5, 180), _silence(0.5)])
    path = tmp_path / "synthetic.wav"
    sf.write(path, audio, SR)
    a, sr = load_wav(path)
    segs = energy_vad(a, sr)
    assert len(segs) == 3
    assert abs(segs[0][1] - 2.0) < 0.1
    assert abs(segs[1][0] - 5.0) < 0.1
    # silence before answer, using question end from "words" (2.0) and first answer word (5.05)
    s = silence_before_answer(2.0, 5.05, segs)
    assert abs(s - 3.0) < 0.15
    pauses = pauses_in_range(5.0, 8.0, segs, 0.7)
    assert len(pauses) == 1
    assert abs((pauses[0][1] - pauses[0][0]) - 1.0) < 0.15


def test_silence_before_answer_prefers_vad_onset():
    # Whisper said first word starts at 3.0 but VAD shows speech resumed at 4.2 (stretched word)
    speech = [(0.0, 2.0), (4.2, 9.0)]
    # VAD onset (4.2) is >0.5 s after the first word → fall back to word timing
    assert abs(silence_before_answer(2.0, 3.0, speech) - 1.0) < 1e-6
    # VAD onset within the window → VAD wins over the earlier word timestamp
    assert abs(silence_before_answer(2.0, 4.0, speech) - 2.2) < 1e-6


def test_silence_before_answer_continuous_speech():
    speech = [(0.0, 9.0)]
    assert silence_before_answer(2.0, 2.4, speech) == 0.0


def test_silence_before_answer_no_vad():
    assert abs(silence_before_answer(2.0, 3.25, []) - 1.25) < 1e-6


def test_pauses_threshold():
    speech = [(0, 1), (1.5, 2), (3.0, 4)]
    p = pauses_in_range(0, 4, speech, 0.7)
    assert p == [(2.0, 3.0)]


def test_pauses_from_words():
    words = [{"s": 0, "e": 0.4}, {"s": 0.5, "e": 0.9}, {"s": 2.0, "e": 2.3}]
    assert pauses_from_words(words, 0.7) == [(0.9, 2.0)]
