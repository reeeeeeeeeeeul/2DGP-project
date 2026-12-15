"""Sound effects, loaded on first use from resource/sounds."""

import pico2d

from decoration import RESOURCE_ROOT


SOUND_ROOT = RESOURCE_ROOT / "sounds"
# SDL_mixer plays each effect on a free channel; allow plenty of overlap.
CHANNEL_COUNT = 16

_loaded: dict[str, pico2d.pico2d.Wav | None] = {}


def open_channels() -> None:
    """Make room for overlapping effects. Call before setting the volume,
    since new channels start at full volume."""
    if pico2d.pico2d.audio_on:
        pico2d.Mix_AllocateChannels(CHANNEL_COUNT)


def play(name: str) -> None:
    """Play resource/sounds/<name>.wav; quietly does nothing without audio."""
    if not pico2d.pico2d.audio_on:
        return
    if name not in _loaded:
        try:
            _loaded[name] = pico2d.load_wav(str(SOUND_ROOT / f"{name}.wav"))
        except IOError:
            _loaded[name] = None
    sound = _loaded[name]
    if sound is not None:
        sound.play()


_music: pico2d.pico2d.Music | None = None
_music_name: str | None = None


def play_music(name: str) -> None:
    """Loop resource/sounds/<name>.wav as background music.

    Keeps playing, without restarting, if that track is already on.
    """
    global _music, _music_name
    if not pico2d.pico2d.audio_on or name == _music_name:
        return
    stop_music()
    try:
        _music = pico2d.load_music(str(SOUND_ROOT / f"{name}.wav"))
    except IOError:
        return
    _music_name = name
    # Playing music does not change the music volume set from the settings.
    _music.repeat_play()


def stop_music() -> None:
    global _music, _music_name
    if _music is not None:
        _music.stop()
    _music, _music_name = None, None


def release() -> None:
    """Free every loaded sound (before the audio device closes)."""
    stop_music()
    _loaded.clear()
