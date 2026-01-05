"""
Download sounds from MyInstants.com based on URLs in text files.
Reads correct.txt, incorrect (incorrect.txt), and outtro.txt files.
"""

import os
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import time

# Directory setup
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CORRECT_DIR = os.path.join(SCRIPT_DIR, "correct")
INCORRECT_DIR = os.path.join(SCRIPT_DIR, "incorrect_sounds")
OUTTRO_DIR = os.path.join(SCRIPT_DIR, "outtro")

# Text files containing URLs
CORRECT_FILE = os.path.join(SCRIPT_DIR, "correct.txt")
INCORRECT_FILE = os.path.join(SCRIPT_DIR, "incorrect")  # Note: no .txt extension
OUTTRO_FILE = os.path.join(SCRIPT_DIR, "outtro.txt")


def create_directories():
    """Create output directories if they don't exist."""
    for directory in [CORRECT_DIR, INCORRECT_DIR, OUTTRO_DIR]:
        os.makedirs(directory, exist_ok=True)
        print(f"📁 Directory ready: {directory}")


def read_urls_from_file(filepath):
    """Read URLs from a text file, one per line."""
    urls = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and line.startswith('http'):
                    urls.append(line)
        print(f"📄 Found {len(urls)} URLs in {os.path.basename(filepath)}")
    except FileNotFoundError:
        print(f"❌ File not found: {filepath}")
    return urls


def get_sound_name_from_url(url):
    """Extract sound name from MyInstants URL."""
    # Pattern: /instant/sound-name-12345/
    match = re.search(r'/instant/([^/?]+)', url)
    if match:
        return match.group(1)
    return "unknown_sound"


def download_sound_from_myinstants(url, output_dir, index=0):
    """
    Download a sound from MyInstants.com.
    The page contains the audio file URL which we need to extract.
    """
    sound_name = get_sound_name_from_url(url)
    output_path = os.path.join(output_dir, f"{sound_name}.mp3")
    
    # Skip if already downloaded
    if os.path.exists(output_path):
        print(f"⏭️  Already exists: {sound_name}.mp3")
        return True
    
    try:
        # Get the page HTML
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Parse HTML to find audio URL
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Method 1: Look for the play button with data-url attribute
        play_button = soup.find('button', {'id': 'instant-page-button-element'})
        if play_button and play_button.get('data-url'):
            audio_url = play_button['data-url']
        else:
            # Method 2: Look for audio/source tags
            audio_tag = soup.find('audio')
            if audio_tag:
                source = audio_tag.find('source')
                if source and source.get('src'):
                    audio_url = source['src']
                elif audio_tag.get('src'):
                    audio_url = audio_tag['src']
                else:
                    audio_url = None
            else:
                # Method 3: Look for any .mp3 link in the page
                mp3_match = re.search(r'(https?://[^"\']+\.mp3)', response.text)
                if mp3_match:
                    audio_url = mp3_match.group(1)
                else:
                    print(f"❌ Could not find audio URL for: {sound_name}")
                    return False
        
        # Make URL absolute if needed
        if audio_url and not audio_url.startswith('http'):
            audio_url = urljoin('https://www.myinstants.com', audio_url)
        
        # Download the audio file
        print(f"⬇️  Downloading: {sound_name}.mp3")
        audio_response = requests.get(audio_url, headers=headers, timeout=30)
        audio_response.raise_for_status()
        
        # Save the file
        with open(output_path, 'wb') as f:
            f.write(audio_response.content)
        
        print(f"✅ Downloaded: {sound_name}.mp3 ({len(audio_response.content) / 1024:.1f} KB)")
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Error downloading {sound_name}: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error for {sound_name}: {e}")
        return False


def download_all_sounds(urls, output_dir, category_name):
    """Download all sounds from a list of URLs to a specific directory."""
    print(f"\n{'='*50}")
    print(f"🎵 Downloading {category_name} sounds...")
    print(f"{'='*50}")
    
    success_count = 0
    fail_count = 0
    
    for i, url in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] ", end="")
        if download_sound_from_myinstants(url, output_dir, i):
            success_count += 1
        else:
            fail_count += 1
        
        # Small delay to be respectful to the server
        time.sleep(0.5)
    
    print(f"\n📊 {category_name}: {success_count} succeeded, {fail_count} failed")
    return success_count, fail_count


def main():
    print("🔊 MyInstants Sound Downloader")
    print("=" * 50)
    
    # Create output directories
    create_directories()
    
    # Read URLs from files
    correct_urls = read_urls_from_file(CORRECT_FILE)
    incorrect_urls = read_urls_from_file(INCORRECT_FILE)
    outtro_urls = read_urls_from_file(OUTTRO_FILE)
    
    total_success = 0
    total_fail = 0
    
    # Download all categories
    if correct_urls:
        s, f = download_all_sounds(correct_urls, CORRECT_DIR, "CORRECT")
        total_success += s
        total_fail += f
    
    if incorrect_urls:
        s, f = download_all_sounds(incorrect_urls, INCORRECT_DIR, "INCORRECT")
        total_success += s
        total_fail += f
    
    if outtro_urls:
        s, f = download_all_sounds(outtro_urls, OUTTRO_DIR, "OUTTRO")
        total_success += s
        total_fail += f
    
    # Final summary
    print("\n" + "=" * 50)
    print("📊 FINAL SUMMARY")
    print("=" * 50)
    print(f"✅ Total downloaded: {total_success}")
    print(f"❌ Total failed: {total_fail}")
    print(f"📁 Sounds saved to:")
    print(f"   - Correct:   {CORRECT_DIR}")
    print(f"   - Incorrect: {INCORRECT_DIR}")
    print(f"   - Outtro:    {OUTTRO_DIR}")


if __name__ == "__main__":
    main()
