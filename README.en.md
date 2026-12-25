# Cardcaptor Sakura: Tomoeda Grand Sports Day (Game Boy Color)

[Español](README.md) · **English**

Unofficial patch that translates the Game Boy Color game
*Cardcaptor Sakura: Tomoeda Shōgakkō Daiundōkai* (MTO, 2000) from Japanese into English.
A Latin American Spanish patch is also included.

It covers the dialogue, menus, lettering drawn as graphics, event rules, character profiles, the album
and the postcard editor, which now types the English alphabet.

## Screenshots

| ![White Team title screen](docs/capturas/en/titulo_blanco.png) | ![Red Team title screen](docs/capturas/en/titulo_rojo.png) | ![Main menu](docs/capturas/en/menu.png) |
|:-:|:-:|:-:|
| ![Story scene](docs/capturas/en/historia.png) | ![Event list](docs/capturas/en/pruebas.png) | ![Event rules](docs/capturas/en/reglas.png) |
| ![100m Dash](docs/capturas/en/carrera.png) | ![Postcard editor](docs/capturas/en/postales.png) | ![Awards ceremony](docs/capturas/en/premio.png) |

## How to apply the patch

This repository **does not contain the game**. You need your own copy of the Japanese ROM
(2,097,152 bytes, CRC32 `f78f7998`, SHA-1 `1809154979b289750b572a61da1dc93b1b76360f`).

1. Open a BPS patcher such as Flips or Rom Patcher JS.
2. Download the English patch from [Releases](https://github.com/Ashnard/cardcaptor-sakura-gbc-translation/releases) (or use `patch/sakura_en.bps`), then choose it along with your original ROM.
3. Play the result in an emulator or on a Game Boy Color cartridge.

The patched English ROM has CRC32 `3ff4895a` and SHA-1 `cafb76cb1888419b7b2cd75ad0bc34c4ef170805`.

## Building from source

With Python 3 (no dependencies), save the original ROM as `rom.gbc` in this folder and run:

```
python -X utf8 tools/build.py en
```

The results go to `build/`. The dialogue is in `src/script_en.txt` and the graphic labels in `src/labels_en.txt`.

## Translation notes

- Translated from the Japanese text, using the original names rather than those of the *Cardcaptors* dub:
  Syaoran, Tomoyo, Toya, Yukito, Kero-chan. Sakura keeps her "Hoe?!" and "Hanyaaa~".
- Kero's Osaka dialect is written as relaxed, folksy English.
- The spellings of minor characters (Rei Tachibana, Youko Nakagawa) follow the game or are my own choice,
  as are the event names.
- The title lettering is original, not the official logo.
- Tested in an emulator, including continuing a saved game. A full playthrough from start to finish, real
  hardware, two-player link and the Game Boy Printer are untested.

## Credits

- Working method: the [translate-retro-game](https://github.com/mtlgames/translate-retro-game) skill, by mtlgames.
- Test emulator: [gbemu-cli](https://github.com/gopherbone/gbemu-cli), based on [SameBoy](https://github.com/LIJI32/SameBoy), by Lior Halphon.
- AI notice: the translation, graphics and code were made with the help of artificial intelligence
  (Claude, by Anthropic) and may contain mistakes.

Non-profit fan project, not affiliated with CLAMP, Kodansha, NEP21 or MTO, who own their respective works.

## License

The tools and the translations are under the [MIT License](LICENSE). The game, its characters and its original
artwork belong to their respective owners and are not covered by it.
