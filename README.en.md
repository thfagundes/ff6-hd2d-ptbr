[Português](README.md) | **English**

# Final Fantasy VI in Brazilian Portuguese for FF6 HD-2D

IPS patch for the US *Final Fantasy III* ROM (SNES), made to run on [FF6 HD-2D](https://github.com/saieno/FF6-HD2D) as "Fully supported". The patched game is in Brazilian Portuguese.

[![Watch the demo video on X](imagens/capa-video.jpg)](https://x.com/thfagundes/status/2138315626368168227)

[Watch the demo video on X](https://x.com/thfagundes/status/2138315626368168227) (1 minute, with sound)

## About the translation

This project is a **Brazilian Portuguese (PT-BR) adaptation of the European Portuguese (PT-PT) translation by Arashi / GTP**. It is not a new translation: credit for the original work belongs to Arashi / GTP. Building on it, this adaptation moved the text to Brazilian Portuguese and made the ROM compatible with FF6 HD-2D. It also reverses the censorship of the US version and uses the US character names.

**This repository does not contain the ROM or FF6 HD-2D.** You need to have both.

## How to apply

1. Get your **Final Fantasy III (USA) 1.0 ROM, without a header**: 3,145,728 bytes, SHA-1 `4f37e4274ac3b2ea1bedb08aa149d8fc5bb676e7`.
2. Make a copy of it.
3. Apply `FF6 HD-2D (PT-BR).ips` to the copy with Floating IPS or Lunar IPS.
4. Check the result: 4,194,304 bytes, SHA-1 `3ac211f5fbfba364b7a14f5b3568c10bfefc0833`.
5. Open the patched ROM in FF6 HD-2D.

The CRC32 is deliberately the same as the original ROM's (`A27F1C7A`): that is how the player recognizes the game. The full walkthrough is in the `.nfo` file.

**Saves:** to the player, this ROM and the US one are the same game and share the same folder. Don't load a quick save made with one version in the other.

## What changes from the original translation

- Internal name and CRC32 compatible with FF6 HD-2D.
- Fixed map, event and world map data that had been changed by mistake.
- Fixed visual glitches in shops, on the save screen and in the esper details.
- Dialogue, menus, items, spells, attacks and battle lines in Brazilian Portuguese, with the accented letters that were missing.
- First dialogue as in the original game, without the credit screen the translation had added. The credit is in this README and in the `.nfo`.
- Character names as in the US version: Terra, Locke, Sabin, Strago, Kefka, Gestahl, Banon, Maduin and Vicks.
- US censorship reversed using the Japanese graphics: six enemy and esper sprites, three final battle backgrounds and the "PUB" signs (except in Nikeah, where HD-2D only recognizes the US sign). The logo is unchanged.

## What was tested

On Windows 11, with FF6 HD-2D 1.0.0a:

- **Full game**, played by thfagundes, with no crashes so far.
- **Accelerated automated test**, with each segment run in isolation and enemies at 1 HP: all 3,084 dialogues, 572 of 576 battle formations and 1,548 of 1,697 event and map segments completed. The other 153 hit the time limit: 152 also stopped on the US ROM, and the remaining one finished when repeated with more time.
- **By sampling:** shops, menus, saves, sound and parts of the opera, the end of the world and the ending.

No crash caused by the patch was found.

## Reporting a bug

Use the [bug report form](https://github.com/thfagundes/ff6-hd2d-ptbr/issues/new?template=bug_report_en.md) ([em português](https://github.com/thfagundes/ff6-hd2d-ptbr/issues/new?template=bug_report_pt.md)). You need a GitHub account. If you can, check first whether the problem also happens on the unpatched US ROM.

## Building the ROM from the code

Requires Python 3, the US 1.0 ROM, the Japanese *Final Fantasy VI* 1.0 ROM (CRC32 `45EF5AC8`) and the 4 MB ROM with the original translation (CRC32 `FA8235E3`):

```
python adaptar_rom.py "translated.smc" "original.sfc" "japanese.sfc" "output.sfc"
```

- `adaptar_rom.py`: FF6 HD-2D compatibility and data fixes.
- `revisao_texto.py`: writes the fonts and the revised text.
- `restaurar_jp.py`: brings over from the Japanese ROM the graphics censored in the US one.
- `textos/`: the text, in editable files.

## Support

The patch is free. If you would like to support the adaptation work, contributions are optional: [buymeacoffee.com/thfagundes](https://buymeacoffee.com/thfagundes).

## Credits

- Original PT-PT translation: Arashi / GTP
- Adaptation to PT-BR and to FF6 HD-2D: [thfagundes](https://x.com/thfagundes)
- FF6 HD-2D: [saieno / Saieno Studios](https://github.com/saieno/FF6-HD2D)
- Disassembly used as reference: [everything8215/ff6](https://github.com/everything8215/ff6)
- Original game: Square (now Square Enix)

Free, unofficial fan project, not affiliated with Square Enix, Nintendo or Saieno Studios. Do not distribute the ROM, original or modified.
