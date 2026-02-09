#!/usr/bin/env python3
"""
Wolfenstein 3D / Spear of Destiny Sound Extractor from VSWAP files
Extracts uncompressed digitized sounds from VSWAP files for:
- Wolfenstein 3D Shareware (WL1)
- Wolfenstein 3D Registered (WL6)
- Spear of Destiny Demo (SDM/SD1)
- Spear of Destiny Full (SOD)
- Spear of Destiny Mission Packs (SD2, SD3)

VSWAP stores digitized sounds with a directory in the LAST chunk containing
(page, length) pairs for each sound. The wolfdigimap array from WL_MAIN.C 
(compiled with different #defines for Wolf3D vs Spear) maps sound enum IDs 
to indices in this directory.

Structure:
1. Header: num_chunks, sprite_start, sound_start
2. Chunk offset table
3. Wall/sprite/sound chunks (sounds start at chunk sound_start)
4. LAST chunk: digitized sound directory (array of page,length pairs)

The wolfdigimap maps sound names to directory indices (not direct page numbers):
- Wolf3D: Compiled without SPEAR define
- Spear Demo: Compiled with SPEAR and SPEARDEMO defines
- Spear Full: Compiled with SPEAR define only

Example: HALTSND → directory index 0 → reads directory[0] = (page, length)
"""

import struct  # For unpacking binary data from the VSWAP file
from pathlib import Path  # For cross-platform file path handling

# The sample rate used by all Wolf3D/Spear games for digitized sounds
# This is 7042 Hz (roughly 1/2 of PC Speaker's typical 14.318 MHz / 2048)
WOLF3D_SAMPLE_RATE = 7042

# ============================================================================
# SOUND MAPPING TABLES
# ============================================================================
# These dictionaries map directory indices to sound effect names.
# The wolfdigimap array in WL_MAIN.C contains pairs: (SOUND_ENUM, directory_index)
# We've inverted this to: {directory_index: "SOUND_NAME"}
# 
# Important: The directory index is NOT the same as the chunk number!
# The directory (last chunk) contains (page, length) pairs.
# Directory index N gives you page P, then the actual sound is at chunk (sound_start + P)
#
# Note: These maps have gaps (e.g., WL1 has 0-15, 20-22, 32) because the
# wolfdigimap doesn't assign sounds to every sequential directory index.

# Wolfenstein 3D Shareware (WL1) - First episode only
# Contains basic sounds: weapons, guards, doors, plus a few extras
# Missing many boss and enemy sounds from the full game
SOUND_MAP_WL1 = {
    0: "HALTSND",
    1: "DOGBARKSND",
    2: "CLOSEDOORSND",
    3: "OPENDOORSND",
    4: "ATKMACHINEGUNSND",
    5: "ATKPISTOLSND",
    6: "ATKGATLINGSND",
    7: "SCHUTZADSND",
    8: "GUTENTAGSND",
    9: "MUTTISND",
    10: "BOSSFIRESND",
    11: "SSFIRESND",
    12: "DEATHSCREAM1SND",
    13: "DEATHSCREAM2SND",  # Also DEATHSCREAM3SND
    14: "TAKEDAMAGESND",
    15: "PUSHWALLSND",
    20: "LEBENSND",
    21: "NAZIFIRESND",
    22: "SLURPIESND",
    32: "YEAHSND",
}

# Wolfenstein 3D Registered (WL6) - Full 6 episodes
# Adds all boss sounds, extra death screams, and enemy dialogue
# Indices 16-19: Dog death, ahh, die, eva
# Indices 23-31: German phrases, boss sounds, level complete
# Indices 33-45: More death screams, boss-specific sounds
SOUND_MAP_WL6 = {
    0: "HALTSND",
    1: "DOGBARKSND",
    2: "CLOSEDOORSND",
    3: "OPENDOORSND",
    4: "ATKMACHINEGUNSND",
    5: "ATKPISTOLSND",
    6: "ATKGATLINGSND",
    7: "SCHUTZADSND",
    8: "GUTENTAGSND",
    9: "MUTTISND",
    10: "BOSSFIRESND",
    11: "SSFIRESND",
    12: "DEATHSCREAM1SND",
    13: "DEATHSCREAM2SND",  # Also DEATHSCREAM3SND
    14: "TAKEDAMAGESND",
    15: "PUSHWALLSND",
    16: "DOGDEATHSND",
    17: "AHHHGSND",
    18: "DIESND",
    19: "EVASND",
    20: "LEBENSND",
    21: "NAZIFIRESND",
    22: "SLURPIESND",
    23: "TOT_HUNDSND",
    24: "MEINGOTTSND",
    25: "SCHABBSHASND",
    26: "HITLERHASND",
    27: "SPIONSND",
    28: "NEINSOVASSND",
    29: "DOGATTACKSND",
    30: "LEVELDONESND",
    31: "MECHSTEPSND",
    32: "YEAHSND",
    33: "SCHEISTSND",
    34: "DEATHSCREAM4SND",
    35: "DEATHSCREAM5SND",
    36: "DONNERSND",
    37: "EINESND",
    38: "ERLAUBENSND",
    39: "DEATHSCREAM6SND",
    40: "DEATHSCREAM7SND",
    41: "DEATHSCREAM8SND",
    42: "DEATHSCREAM9SND",
    43: "KEINSND",
    44: "MEINSND",
    45: "ROSESND",
}

# Spear of Destiny Demo (SDM/SD1) - Limited sound set
# Missing dog sounds (index 1) and most boss-specific sounds
# Compiled with both SPEAR and SPEARDEMO defines in WL_MAIN.C
SOUND_MAP_SDM = {
    0: "HALTSND",
    2: "CLOSEDOORSND",
    3: "OPENDOORSND",
    4: "ATKMACHINEGUNSND",
    5: "ATKPISTOLSND",
    6: "ATKGATLINGSND",
    7: "SCHUTZADSND",
    8: "BOSSFIRESND",
    9: "SSFIRESND",
    10: "DEATHSCREAM1SND",
    11: "DEATHSCREAM2SND",
    12: "TAKEDAMAGESND",
    13: "PUSHWALLSND",
    15: "AHHHGSND",
    16: "LEBENSND",
    17: "NAZIFIRESND",
    18: "SLURPIESND",
    22: "LEVELDONESND",
    23: "DEATHSCREAM4SND",  # Also DEATHSCREAM3SND (doubly-mapped)
    24: "DEATHSCREAM5SND",
    25: "DEATHSCREAM6SND",
    26: "DEATHSCREAM7SND",
    27: "DEATHSCREAM8SND",
    28: "DEATHSCREAM9SND",
    38: "GETGATLINGSND",
}

# Spear of Destiny Full (SOD) - Complete sound set
# Adds boss sounds: Trans Grosse, Wilhelm Strasse, Uber Mutant,
# Death Knight, and Angel of Death
# Also used by Mission Packs SD2 and SD3 (same sound set)
# Compiled with SPEAR define (without SPEARDEMO) in WL_MAIN.C
SOUND_MAP_SOD = {
    0: "HALTSND",
    1: "DOGBARKSND",
    2: "CLOSEDOORSND",
    3: "OPENDOORSND",
    4: "ATKMACHINEGUNSND",
    5: "ATKPISTOLSND",
    6: "ATKGATLINGSND",
    7: "SCHUTZADSND",
    8: "BOSSFIRESND",
    9: "SSFIRESND",
    10: "DEATHSCREAM1SND",
    11: "DEATHSCREAM2SND",
    12: "TAKEDAMAGESND",
    13: "PUSHWALLSND",
    14: "DOGDEATHSND",
    15: "AHHHGSND",
    16: "LEBENSND",
    17: "NAZIFIRESND",
    18: "SLURPIESND",
    19: "SPIONSND",
    20: "NEINSOVASSND",
    21: "DOGATTACKSND",
    22: "LEVELDONESND",
    23: "DEATHSCREAM4SND",  # Also DEATHSCREAM3SND (doubly-mapped)
    24: "DEATHSCREAM5SND",
    25: "DEATHSCREAM6SND",
    26: "DEATHSCREAM7SND",
    27: "DEATHSCREAM8SND",
    28: "DEATHSCREAM9SND",
    29: "TRANSSIGHTSND",
    30: "TRANSDEATHSND",
    31: "WILHELMSIGHTSND",
    32: "WILHELMDEATHSND",
    33: "UBERDEATHSND",
    34: "KNIGHTSIGHTSND",
    35: "KNIGHTDEATHSND",
    36: "ANGELSIGHTSND",
    37: "ANGELDEATHSND",
    38: "GETGATLINGSND",
    39: "GETSPEARSND",
}


def create_wav_header(sample_rate, num_samples):
    """Create WAV header for 8-bit mono PCM
    
    WAV file structure:
    - RIFF header: 'RIFF' + file_size + 'WAVE'
    - fmt chunk: format details (PCM, mono, 8-bit)
    - data chunk: 'data' + data_size + actual audio data
    
    Args:
        sample_rate: Samples per second (7042 for Wolf3D)
        num_samples: Total number of audio samples (= file size for 8-bit)
    
    Returns:
        44-byte WAV header ready to prepend to raw PCM data
    """
    byte_rate = sample_rate  # For 8-bit mono: bytes/sec = samples/sec
    data_size = num_samples  # For 8-bit: num_samples = num_bytes
    
    # RIFF header: 'RIFF' + (36 + data_size) + 'WAVE'
    # 36 = size of fmt chunk (24 bytes) + data chunk header (8 bytes) + 4 bytes for 'WAVE'
    header = struct.pack('<4sI4s', b'RIFF', 36 + data_size, b'WAVE')
    
    # fmt chunk: describes the audio format
    # '<4sIHHIIHH' = 'fmt ', chunk_size, format, channels, sample_rate, byte_rate, block_align, bits_per_sample
    # format=1 (PCM), channels=1 (mono), block_align=1 (1 byte per sample), bits=8
    header += struct.pack('<4sIHHIIHH', b'fmt ', 16, 1, 1, 
                         sample_rate, byte_rate, 1, 8)
    
    # data chunk header: 'data' + size of audio data
    header += struct.pack('<4sI', b'data', data_size)
    
    return header


def extract_sounds_from_vswap(vswap_path, output_dir):
    """Extract all digitized sounds from VSWAP file
    
    VSWAP file structure:
    1. Header (6 bytes):
       - num_chunks (2 bytes): Total number of chunks in file
       - sprite_start (2 bytes): First chunk index containing sprites
       - sound_start (2 bytes): First chunk index containing sounds
    
    2. Chunk Offset Table (num_chunks * 4 bytes):
       - Array of 32-bit file offsets for each chunk
    
    3. Chunk Data:
       - Walls (chunks 0 to sprite_start-1)
       - Sprites (chunks sprite_start to sound_start-1)
       - Sounds (chunks sound_start to num_chunks-2)
    
    4. Sound Directory (last chunk, chunk num_chunks-1):
       - Array of (page, length) pairs (each 4 bytes)
       - page: chunk offset relative to sound_start
       - length: size of PCM data in bytes
       - Terminated by 0xFFFF or 0-length entry
    
    Args:
        vswap_path: Path to VSWAP.* file
        output_dir: Directory to write extracted .wav files
    """
    
    vswap_path = Path(vswap_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)  # Create output dir if needed
    
    # Detect game version from filename and select appropriate sound mapping
    # Auto-detect game version by filename pattern
    # VSWAP files are typically named VSWAP.WL1, VSWAP.WL6, VSWAP.SOD, etc.
    filename_upper = vswap_path.name.upper()
    
    # Check in order of specificity (SOD variants before WL variants)
    if 'SOD' in filename_upper:
        version = "SOD (Spear of Destiny)"
        sound_map = SOUND_MAP_SOD
    elif 'SDM' in filename_upper or 'SD1' in filename_upper:
        version = "SDM (Spear of Destiny Demo)"
        sound_map = SOUND_MAP_SDM
    elif 'SD2' in filename_upper:
        version = "SD2 (Spear Mission 2)"
        sound_map = SOUND_MAP_SOD  # Mission packs use same sounds as SOD
    elif 'SD3' in filename_upper:
        version = "SD3 (Spear Mission 3)"
        sound_map = SOUND_MAP_SOD  # Mission packs use same sounds as SOD
    elif 'WL6' in filename_upper:
        version = "WL6 (Registered)"
        sound_map = SOUND_MAP_WL6
    elif 'WL1' in filename_upper:
        version = "WL1 (Shareware)"
        sound_map = SOUND_MAP_WL1
    else:
        # Fallback to WL6 if we can't determine version
        version = "Unknown"
        sound_map = SOUND_MAP_WL6
    
    with open(vswap_path, 'rb') as f:
        # ====================================================================
        # STEP 1: Read the 6-byte VSWAP header
        # ====================================================================
        # All values are little-endian unsigned 16-bit integers
        num_chunks = struct.unpack('<H', f.read(2))[0]    # Total chunks in file
        sprite_start = struct.unpack('<H', f.read(2))[0]  # First sprite chunk
        sound_start = struct.unpack('<H', f.read(2))[0]   # First sound chunk
        
        print(f"\nProcessing {vswap_path.name} - {version}")
        print(f"  Chunks: {num_chunks}, Sprite start: {sprite_start}, Sound start: {sound_start}")
        
        # ====================================================================
        # STEP 2: Read the chunk offset table
        # ====================================================================
        # The offset table immediately follows the header
        # It contains num_chunks entries, each a 32-bit file offset
        chunk_offsets = []
        for i in range(num_chunks):
            offset = struct.unpack('<I', f.read(4))[0]  # Little-endian 32-bit offset
            chunk_offsets.append(offset)
        
        # ====================================================================
        # STEP 3: Read the digitized sound directory (last chunk)
        # ====================================================================
        # The last chunk (chunk_offsets[-1]) contains the sound directory
        # Format: array of (page, length) pairs, each pair is 4 bytes (2 words)
        #   - page (2 bytes): chunk offset relative to sound_start
        #   - length (2 bytes): size of PCM data in bytes
        # 
        # Example: If directory[5] = (page=3, length=1024) and sound_start=100,
        #          then the sound data is in chunk 103, and is 1024 bytes long
        last_chunk_offset = chunk_offsets[-1]
        f.seek(last_chunk_offset)  # Jump to the directory chunk
        
        # Read directory entries until we hit end marker or invalid data
        digi_directory = []
        while True:
            data = f.read(4)  # Read one (page, length) pair
            if len(data) < 4:
                break  # EOF reached
            
            page, length = struct.unpack('<HH', data)  # Unpack as 2 unsigned shorts
            
            # Check for termination conditions
            if page == 0xFFFF or length == 0:  # End marker or invalid entry
                break
            
            digi_directory.append((page, length))
            
            # Safety limit: no Wolf3D game has more than ~46 digitized sounds
            if len(digi_directory) >= 60:
                break
        
        print(f"  Found {len(digi_directory)} digitized sounds in directory\n")
        
        # ====================================================================
        # STEP 4: Extract each sound using the appropriate sound map
        # ====================================================================
        # Iterate through the sound map for this game version
        # The map tells us which directory index corresponds to which sound name
        extracted = 0
        for digi_idx in sorted(sound_map.keys()):
            sound_name = sound_map[digi_idx]
            
            # Validate that the directory index exists
            if digi_idx >= len(digi_directory):
                print(f"  [Digi {digi_idx:2d}] {sound_name:25s} - Beyond directory")
                continue
            
            # Get the (page, length) pair from the directory
            page, length = digi_directory[digi_idx]
            
            # Calculate absolute chunk index
            # page is relative to sound_start, so: absolute = sound_start + page
            # Example: sound_start=100, page=5 → chunk 105
            absolute_chunk_idx = sound_start + page
            
            # Validate chunk index is within bounds
            if absolute_chunk_idx >= len(chunk_offsets):
                print(f"  [Digi {digi_idx:2d}] {sound_name:25s} - Invalid page ({page})")
                continue
            
            # Get the file offset for this chunk and read the PCM data
            chunk_offset = chunk_offsets[absolute_chunk_idx]
            
            # Sanity check: sounds should be between 1 byte and ~100KB
            if length <= 0 or length > 100000:
                print(f"  [Digi {digi_idx:2d}] {sound_name:25s} - Invalid length ({length})")
                continue
            
            # Read the raw PCM audio data
            f.seek(chunk_offset)
            pcm_data = f.read(length)
            
            # Verify we actually read data
            if len(pcm_data) == 0:
                print(f"  [Digi {digi_idx:2d}] {sound_name:25s} - Empty")
                continue
            
            # ================================================================
            # Create WAV file from raw PCM data
            # ================================================================
            # Wolf3D stores sounds as raw 8-bit unsigned PCM at 7042 Hz
            # We add a standard WAV header to make it playable
            wav_header = create_wav_header(WOLF3D_SAMPLE_RATE, len(pcm_data))
            wav_data = wav_header + pcm_data  # Concatenate header + audio data
            
            # Write the complete WAV file
            wav_path = output_dir / f"{sound_name}.wav"
            with open(wav_path, 'wb') as out:
                out.write(wav_data)
            
            # Calculate and display sound duration for user feedback
            duration_ms = (len(pcm_data) / WOLF3D_SAMPLE_RATE) * 1000
            print(f"  [Digi {digi_idx:2d}] Page {page:2d} {sound_name:25s} ({len(pcm_data):5d} bytes, {duration_ms:5.0f}ms)")
            extracted += 1
    
    print(f"\n  Extracted {extracted} sounds to: {output_dir}\n")
    return extracted


# ============================================================================
# MAIN EXECUTION
# ============================================================================
if __name__ == "__main__":
    import sys
    
    print("=" * 70)
    print("Wolfenstein 3D / Spear of Destiny Sound Extractor")
    print("=" * 70)
    
    # List of all known VSWAP files to search for
    # Each tuple is (filename, output_directory_name)
    # The script will process any files it finds in the current directory
    vswap_files = [
        ("VSWAP.WL1", "extracted_sounds_wl1"),  # Wolf3D Shareware
        ("VSWAP.WL6", "extracted_sounds_wl6"),  # Wolf3D Registered
        ("VSWAP.SOD", "extracted_sounds_sod"),  # Spear of Destiny
        ("VSWAP.SDM", "extracted_sounds_sdm"),  # Spear Demo
        ("VSWAP.SD1", "extracted_sounds_sd1"),  # Spear Demo (alternate name)
        ("VSWAP.SD2", "extracted_sounds_sd2"),  # Spear Mission 2
        ("VSWAP.SD3", "extracted_sounds_sd3"),  # Spear Mission 3
    ]
    
    # Track statistics across all files
    total_extracted = 0
    processed = 0
    
    # Process each VSWAP file if it exists
    for vswap_name, output_name in vswap_files:
        vswap_path = Path(vswap_name)
        if vswap_path.exists():
            output_dir = Path(output_name)
            count = extract_sounds_from_vswap(str(vswap_path), str(output_dir))
            total_extracted += count
            processed += 1
        else:
            # File not found - skip it silently unless no files found at all
            print(f"\nSkipping {vswap_name} (not found)")
    
    print("=" * 70)
    if processed > 0:
        print(f"Complete! Extracted {total_extracted} sounds from {processed} file(s)")
    else:
        print("No VSWAP files found!")
        print("\nSearched for:")
        for vswap_name, _ in vswap_files:
            print(f"  - {vswap_name}")
    print("=" * 70)
