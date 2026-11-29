"""The transcription and speaker test bench.

With BENCH_RECORD=1 every mic session is saved as a folder under BENCH_DIR:

    session.wav       the whole mic stream
    clips/0001.wav    each line, exactly as it was sent to speech-to-text
    lines.json        what Galla decided live (speaker, text, timings)
    truth.csv         you fill in who really spoke and what they said
    results.json      `python -m app.bench run`: every provider's text for every clip
    report.html       side-by-side report with audio players

`python -m app.bench --help` lists the commands.
"""
from .recorder import LineRecorder

__all__ = ["LineRecorder"]
