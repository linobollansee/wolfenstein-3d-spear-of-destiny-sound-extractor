# Wolfenstein 3D / Spear of Destiny Sound Extractor

A Python script to extract digitized sound effects from VSWAP resource files used in id Software's Wolfenstein 3D and Spear of Destiny games.

## Overview

This tool extracts raw PCM audio data from VSWAP files and converts them to standard WAV format. It automatically detects the game version and uses the appropriate sound mapping from the original source code.

## Supported Games

### Wolfenstein 3D
- **WL1** - Shareware (Episode 1 only) - 20 sounds
- **WL6** - Registered (All 6 episodes) - 46 sounds

### Spear of Destiny
- **SOD** - Full version - 40 sounds
- **SDM/SD1** - Demo version - 27 sounds  
- **SD2** - Mission Pack 2: Return to Danger - 40 sounds
- **SD3** - Mission Pack 3: Ultimate Challenge - 40 sounds

## Requirements

- Python 3.6 or higher
- No external dependencies (uses only standard library)

## Usage

### Basic Usage

Simply place the script in the same directory as your VSWAP files and run:

```bash
python extract_vswap_sounds.py
```

The script will automatically:
1. Search for all known VSWAP files in the current directory
2. Detect the game version from the filename
3. Extract sounds to version-specific output directories
4. Convert raw PCM data to WAV files with proper headers

### Output Directories

Extracted sounds are saved to separate directories per game:

```
extracted_sounds_wl1/    # Wolfenstein 3D Shareware
extracted_sounds_wl6/    # Wolfenstein 3D Registered
extracted_sounds_sod/    # Spear of Destiny
extracted_sounds_sdm/    # Spear of Destiny Demo
extracted_sounds_sd1/    # Spear of Destiny Demo (alternate)
extracted_sounds_sd2/    # Spear Mission Pack 2
extracted_sounds_sd3/    # Spear Mission Pack 3
```

### Output Format

All sounds are extracted as **WAV files** with the following specifications:
- **Format:** 8-bit unsigned PCM
- **Channels:** Mono
- **Sample Rate:** 7042 Hz
- **Naming:** Original sound effect names from source code (e.g., `HALTSND.wav`, `DOGBARKSND.wav`)

## Example Output

```
======================================================================
Wolfenstein 3D / Spear of Destiny Sound Extractor
======================================================================

Processing VSWAP.WL6 - WL6 (Registered)
  Chunks: 663, Sprite start: 106, Sound start: 542
  Found 46 digitized sounds in directory

  [Digi  0] Page  0 HALTSND                   ( 5996 bytes,   851ms)
  [Digi  1] Page  2 DOGBARKSND                ( 3793 bytes,   539ms)
  [Digi  2] Page  3 CLOSEDOORSND              (19995 bytes,  2839ms)
  ...
  [Digi 45] Page 99 ROSESND                   ( 6345 bytes,   901ms)

  Extracted 46 sounds to: extracted_sounds_wl6

======================================================================
Complete! Extracted 46 sounds from 1 file(s)
======================================================================
```

## Sound Examples

### Common Sounds (All Versions)
- `HALTSND` - Guard yelling "Halt!"
- `DOGBARKSND` - Dog barking
- `ATKPISTOLSND` - Pistol firing
- `ATKMACHINEGUNSND` - Machine gun firing
- `OPENDOORSND` / `CLOSEDOORSND` - Door sounds
- `DEATHSCREAM1SND` through `DEATHSCREAM9SND` - Various death sounds

### Wolf3D Registered Exclusive
- `SCHABBSHASND` - Dr. Schabbs sighting
- `HITLERHASND` - Hitler sighting
- `TOT_HUNDSND` - "Tot hund!" (Dead dog)
- `MEINGOTTSND` - "Mein Gott!" (My God)

### Spear of Destiny Exclusive
- `TRANSSIGHTSND` / `TRANSDEATHSND` - Trans Grosse boss
- `WILHELMSIGHTSND` / `WILHELMDEATHSND` - Wilhelm Strasse boss
- `KNIGHTSIGHTSND` / `KNIGHTDEATHSND` - Death Knight boss
- `ANGELSIGHTSND` / `ANGELDEATHSND` - Angel of Death boss
- `UBERDEATHSND` - Uber Mutant death
- `GETSPEARSND` - Spear pickup sound

## Technical Details

### VSWAP File Format

VSWAP files contain walls, sprites, and digitized sounds in a chunked format:

```
1. Header (6 bytes):
   - num_chunks (2 bytes): Total number of chunks
   - sprite_start (2 bytes): First sprite chunk index
   - sound_start (2 bytes): First sound chunk index

2. Chunk Offset Table (num_chunks × 4 bytes):
   - Array of 32-bit file offsets

3. Chunk Data:
   - Walls: chunks [0 .. sprite_start-1]
   - Sprites: chunks [sprite_start .. sound_start-1]
   - Sounds: chunks [sound_start .. num_chunks-2]

4. Sound Directory (last chunk):
   - Array of (page, length) pairs
   - page: chunk offset relative to sound_start
   - length: PCM data size in bytes
```

### Sound Mapping

The script uses `wolfdigimap` arrays from the original `WL_MAIN.C` source code, which maps sound enum IDs to directory indices. Different game versions use different compile-time defines:

- **Wolf3D:** Compiled without `SPEAR` define
- **Spear Demo:** Compiled with `SPEAR` + `SPEARDEMO` defines
- **Spear Full:** Compiled with `SPEAR` define only

### Sample Rate

All games use **7042 Hz**, which is approximately:
- 1/2 of the PC Speaker's typical frequency (14.318 MHz ÷ 2048)
- A hardware-friendly rate for the original Sound Blaster cards

### Audio Format

Sounds are stored as:
- **Raw 8-bit unsigned PCM** (values 0-255)
- **Mono** (single channel)
- **No header** in the VSWAP file (header added during extraction)

## File Structure

The script processes VSWAP files in 4 steps:

1. **Read Header** - Get chunk layout information
2. **Read Offset Table** - Build chunk location map
3. **Read Sound Directory** - Get (page, length) pairs for each sound
4. **Extract Sounds** - Read PCM data and wrap in WAV format

## Source Code References

The sound mappings and VSWAP format details are derived from the official Wolfenstein 3D source code release:

- `WL_MAIN.C` - Contains `wolfdigimap` arrays for all game versions
- `AUDIOSOD.H` - Spear of Destiny sound enums
- `AUDIOWL6.H` - Wolfenstein 3D sound enums
- `AUDIOWL1.H` - Shareware sound enums

## Limitations

- **PC Speaker sounds not included** - Only digitized Sound Blaster sounds are extracted
- **AdLib music not extracted** - This tool handles sound effects only, not music
- **Game-specific mappings** - Each game version has a different sound set

## Notes

### Sound Aliasing

Some sound IDs map to the same audio data:
- `DEATHSCREAM2SND` and `DEATHSCREAM3SND` in WL1/WL6 (both use directory index 13)
- `DEATHSCREAM3SND` and `DEATHSCREAM4SND` in Spear (both use directory index 23)

This was a space-saving optimization allowing multiple semantic names for the same audio.

### Missing Sounds

Shareware (WL1) and Spear Demo (SDM) have gaps in their sound maps because:
- They exclude content from registered/full versions
- Some indices are reserved but unused
- Boss-specific sounds are stripped from demos

## License

This extraction tool is provided as-is for educational and archival purposes. The original Wolfenstein 3D and Spear of Destiny assets remain property of id Software and Bethesda Softworks.

## Credits

- **Original Games:** id Software (John Carmack, John Romero, Tom Hall, et al.)
- **VSWAP Format Documentation:** Wolfenstein 3D source code release
- **Extractor Script:** Based on official `wolfdigimap` from WL_MAIN.C

## Version History

- **Current:** Supports all Wolf3D and Spear of Destiny variants with full source-accurate sound mappings
