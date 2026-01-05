"""
Sound Manager - Handle sound effects using only built-in Python libraries
Uses winsound on Windows for playing MP3 files
"""

import os
import random
import threading
from pathlib import Path

# Try to import winsound (Windows only)
try:
    import winsound
    HAS_WINSOUND = True
except ImportError:
    HAS_WINSOUND = False

# Base directory for sounds
SOUND_DIR = Path(__file__).parent / "Sound"

# Sound effect to emoji/icon mapping
SOUND_ICONS = {
    # Correct sounds
    "galaxy-meme": "🌌",
    "wide-putin": "🚶",
    "oh-my-god": "😱",
    "deja-vu": "🚗",
    "wow-anime": "✨",
    "french-meme": "🇫🇷",
    "nani": "😲",
    "snoop-dogg": "🐕",
    "coffin-dance": "⚰️",
    "bing-chilling": "🍦",
    "jojo-ayayay": "💪",
    "we-got-him": "🎯",
    "rat-dance": "🐀",
    "hey-let-her-go": "🎵",
    "galaxy-brain": "🧠",
    "u-got-that": "😎",
    "ok-meme": "👌",
    "fein-fein": "🎶",
    "10-diem": "💯",
    "ghe-chua": "😂",
    "yaaaaaaaay": "🎉",
    "trinh-la-gi": "🤔",
    "pew-pew-vo-tay": "👏",
    "chay-di-cac-chau": "🏃",
    "loi-toi": "🙏",
    "linda-ko-du": "😅",
    "day-no-phai-the": "👍",
    "cut-ra-ngoai": "🚪",
    
    # Incorrect sounds
    "cat-laugh": "😹",
    "meme": "😐",
    "sad-violin": "🎻",
    "error-sounds": "❌",
    "emotional-damage": "💔",
    "meme-final": "😵",
    "instagram-thud": "📱",
    "fart-meme": "💨",
    "dun-dun-dun": "🔔",
    "snore-mimimimi": "😴",
    "999-social-credit": "🚨",
    "asian-meme-huh": "🤨",
    "haha-funny-laugh": "🤣",
    "they-ask-you-how": "😢",
    "bruh-meme": "😑",
    "musica-triste": "😭",
    "faaah": "😤",
    "oi-doi-oi": "😩",
    "thay-giao-ba": "👨‍🏫",
    "chac-la-cau-met": "😓",
    "kha-banh": "🦍",
    "tat-ca-chi-la-vo-nghia": "🤷",
    "linda-jz-ma": "😬",
    "troi-troi-no-lam-gi": "🙄",
    "thoi-thoi-may-dung": "🤐",
    "linda-oi-j-z": "😰",
    "xin-vinh-biet": "👋",
    "gay": "🌈",
    "a-may-chet": "💀",
    
    # Outtro sounds
    "outro-song-xenogenesis": "🏆",
    "we-got-him-meme": "🎯",
}

# Default icons for categories
DEFAULT_ICONS = {
    "correct": "✅",
    "incorrect": "❌", 
    "outtro": "🏁"
}


def get_sound_files(category: str) -> list:
    """Get list of sound files in a category folder."""
    if category == "correct":
        folder = SOUND_DIR / "correct"
    elif category == "incorrect":
        folder = SOUND_DIR / "incorrect_sounds"
    elif category == "outtro":
        folder = SOUND_DIR / "outtro"
    else:
        return []
    
    if not folder.exists():
        return []
    
    return [f for f in folder.iterdir() if f.suffix.lower() == ".mp3"]


def get_random_sound(category: str) -> Path:
    """Get a random sound file from a category."""
    sounds = get_sound_files(category)
    if not sounds:
        return None
    return random.choice(sounds)


def get_icon_for_sound(sound_path: Path) -> str:
    """Get the appropriate icon/emoji for a sound file."""
    if sound_path is None:
        return "🔊"
    
    filename = sound_path.stem.lower()  # filename without extension
    
    # Try to match with known patterns
    for pattern, icon in SOUND_ICONS.items():
        if pattern.lower() in filename:
            return icon
    
    # Return default based on parent folder
    parent_name = sound_path.parent.name
    if parent_name == "correct":
        return DEFAULT_ICONS["correct"]
    elif parent_name == "incorrect_sounds":
        return DEFAULT_ICONS["incorrect"]
    elif parent_name == "outtro":
        return DEFAULT_ICONS["outtro"]
    
    return "🔊"


def play_sound_async(sound_path: Path, duration_seconds: int = 8):
    """Play a sound file asynchronously (non-blocking).
    
    Args:
        sound_path: Path to the sound file
        duration_seconds: How long to keep the player alive (default 8 seconds)
    """
    if sound_path is None or not sound_path.exists():
        return
    
    def _play():
        try:
            import subprocess
            # Use PowerShell with MediaPlayer to play MP3
            # This works without any external dependencies
            ps_script = f'''
            Add-Type -AssemblyName presentationCore
            $player = New-Object System.Windows.Media.MediaPlayer
            $player.Open("{sound_path}")
            $player.Play()
            Start-Sleep -Seconds {duration_seconds}
            $player.Close()
            '''
            subprocess.Popen(
                ['powershell', '-WindowStyle', 'Hidden', '-Command', ps_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=0x08000000  # CREATE_NO_WINDOW
            )
        except Exception as e:
            print(f"[SoundManager] Error playing sound: {e}")
    
    # Run in a separate thread to avoid blocking
    thread = threading.Thread(target=_play, daemon=True)
    thread.start()


# Outro timing configuration
# Maps outro filename patterns to (duration_seconds, delay_before_results_ms)
OUTTRO_TIMING = {
    "outro-song-xenogenesis": (60, 16000),  # 60s duration, show results at 15s
    "we-got-him-meme-song-loud": (30, 8000),  # 30s duration, show results at 8s
}


def get_outro_delay(sound_path: Path) -> int:
    """Get the delay in milliseconds before showing results for an outro sound.
    
    Returns:
        Delay in milliseconds
    """
    if sound_path is None:
        return 2000  # Default 2 seconds
    
    filename = sound_path.stem.lower()
    
    for pattern, (duration, delay) in OUTTRO_TIMING.items():
        if pattern.lower() in filename:
            return delay
    
    return 2000  # Default 2 seconds


def get_outro_duration(sound_path: Path) -> int:
    """Get the duration in seconds for an outro sound.
    
    Returns:
        Duration in seconds
    """
    if sound_path is None:
        return 8
    
    filename = sound_path.stem.lower()
    
    for pattern, (duration, delay) in OUTTRO_TIMING.items():
        if pattern.lower() in filename:
            return duration
    
    return 30  # Default 30 seconds for outro


def play_random_sound(category: str) -> tuple:
    """
    Play a random sound from the specified category.
    Returns (sound_path, icon) tuple.
    """
    sound = get_random_sound(category)
    icon = get_icon_for_sound(sound)
    
    # Use longer duration for outro sounds
    if category == "outtro":
        duration = get_outro_duration(sound)
        play_sound_async(sound, duration_seconds=duration)
    else:
        play_sound_async(sound)
    
    return sound, icon


# Test
if __name__ == "__main__":
    print("Testing Sound Manager...")
    print(f"Correct sounds: {len(get_sound_files('correct'))}")
    print(f"Incorrect sounds: {len(get_sound_files('incorrect'))}")
    print(f"Outtro sounds: {len(get_sound_files('outtro'))}")
    
    sound, icon = play_random_sound("correct")
    print(f"Playing: {sound}")
    print(f"Icon: {icon}")
