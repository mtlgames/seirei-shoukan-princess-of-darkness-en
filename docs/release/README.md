# Seirei Shoukan: Princess of Darkness, English translation v{VERSION}

Unofficial fan translation of **Seirei Shoukan: Princess of Darkness** (精霊召喚 プリンセスオブダークネス, PlayStation,
Shoeisha, 1998, Japan). This download holds a patch only. You need your own dump of the Japanese disc. Do not share
patched discs.

## What is translated

| Part | Status |
|---|---|
| Story, spirit conversations, after-battle talk | Translated |
| Menus, items, skills, battle and system messages | Translated |
| Title cards, narration, attack plates, staff credits | Redrawn in English |
| Voices and songs | Japanese. The story's voiced lines have their English on screen |
| Memory card save title | "Princess of Darkness" (the full title does not fit) |

The publisher's logo stays as it was.

## How to apply

You need the dump as two `.bin` files and a `.cue` (one data track, one audio track). Only Track 1 is patched.

Track 1 of your dump must be:

    {BASE}

(SHA-1 of Track 2, which stays as it is: edb477aebf12a3e5df279cea1c449809b23fb2bc)

1. Copy your dump to a new folder, so the original stays untouched.
2. Apply the `.xdelta` file to **Track 1** with Delta Patcher, or on a command line:

       xdelta3 -d -s "Track 1 of your dump.bin" Seirei_Shoukan_Princess_of_Darkness_EN_v{VERSION}.xdelta "patched Track 1.bin"

3. In your new folder, replace Track 1 with the patched file under **the same file name**, and keep your Track 2 and
   `.cue`.
4. Load the `.cue`.

The patched Track 1 is:

    {PATCHED}

## Playing

- Start the game from power-on. A savestate made on the Japanese game keeps the Japanese text and graphics in memory;
  an in-game save on the memory card is fine.
- Tested in PCSX-Redux. It was not tested on real hardware. PCSX-Redux's recompiler (Dynarec) crashes in the opening
  movie, on the untouched Japanese disc too: turn it off there. DuckStation has not been tested.
- If Japanese text, broken text or a crash shows up, please report it at
  https://github.com/mtlgames/seirei-shoukan-princess-of-darkness-en/issues, with a savestate if you can.

## Credits and notes

- Translation and hacking: Minh-Nhat Ton-That Localization, https://ko-fi.com/minhnhattonthat
- Made with extensive AI assistance (Claude by Anthropic, reviews by OpenAI Codex). Corrections are very welcome.
- Some staff and minor cast names have no printed reading, so their romanization is a likely reading.
- Seirei Shoukan: Princess of Darkness is (c) 1998 Shoeisha. This project is not affiliated with them.
