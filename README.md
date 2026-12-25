# Sakura Card Captors: Gran día de los deportes (Game Boy Color)

**Español** · [English](README.en.md)

Parche no oficial que traduce del japonés al español latinoamericano el juego de Game Boy Color
*Cardcaptor Sakura: Tomoeda Shōgakkō Daiundōkai* (MTO, 2000).

Incluye los diálogos, los menús, los rótulos dibujados como gráficos, las reglas de las pruebas,
los perfiles, el álbum y el editor de postales, que ahora escribe con alfabeto español.

También hay un parche en inglés; sus detalles están en [README.en.md](README.en.md).

## Capturas

| ![Pantalla de título del equipo blanco](docs/capturas/es/titulo_blanco.png) | ![Pantalla de título del equipo rojo](docs/capturas/es/titulo_rojo.png) | ![Menú principal](docs/capturas/es/menu.png) |
|:-:|:-:|:-:|
| ![Escena de la historia](docs/capturas/es/historia.png) | ![Lista de pruebas](docs/capturas/es/pruebas.png) | ![Reglas de una prueba](docs/capturas/es/reglas.png) |
| ![Carrera de 100 metros](docs/capturas/es/carrera.png) | ![Editor de postales con alfabeto español](docs/capturas/es/postales.png) | ![Ceremonia de premios](docs/capturas/es/premio.png) |

## Cómo aplicar el parche

Este repositorio **no contiene el juego**. Necesitas tu propia copia de la ROM japonesa:

| | ROM original | ROM traducida |
|---|---|---|
| Tamaño | 2 097 152 bytes | 2 097 152 bytes |
| CRC32 | `f78f7998` | `0e0a3163` |
| SHA-1 | `1809154979b289750b572a61da1dc93b1b76360f` | `a0fab8b7a734e56c4e5518cc91ed121d71f433e0` |

1. Abre un aplicador de parches BPS, como Flips o Rom Patcher JS.
2. Descarga el parche en español desde [Releases](https://github.com/Ashnard/cardcaptor-sakura-gbc-translation/releases) (o usa `patch/sakura_es.bps`) y elígelo junto con tu ROM original.
3. Juega el archivo resultante en un emulador o en un cartucho para Game Boy Color.

## Compilar desde el código

Con Python 3 (sin dependencias), guarda la ROM original como `rom.gbc` en esta carpeta y ejecuta:

```
python -X utf8 tools/build.py es
```

Los resultados quedan en `build/`. Los textos están en `src/script_es.txt` y las letras en `src/font*.txt`.
Para la versión en inglés, usa `en` en lugar de `es`.

## Notas de la traducción

- Los nombres siguen el doblaje latinoamericano. Donde no encontré una fuente oficial, la elección es
  propia: «Primaria Tomoeda», los nombres de las pruebas y personajes menores como Rei y Youko.
- El logotipo es un rótulo propio con el título latinoamericano, no el logotipo oficial.
- Se probó en emulador, incluido guardar y continuar. Falta probar una partida completa de principio a fin,
  la consola real, el modo de dos jugadores con cable y la Game Boy Printer.

## Créditos

- Método de trabajo: skill [translate-retro-game](https://github.com/mtlgames/translate-retro-game), de mtlgames.
- Emulador de pruebas: [gbemu-cli](https://github.com/gopherbone/gbemu-cli), basado en [SameBoy](https://github.com/LIJI32/SameBoy), de Lior Halphon.
- Aviso de IA: la traducción, los gráficos y el código se hicieron con ayuda de inteligencia artificial
  (Claude, de Anthropic) y pueden contener errores.

Proyecto de fans, sin fines de lucro y sin relación con CLAMP, Kodansha, NEP21 ni MTO, dueños de sus
respectivas obras.

## Licencia

Las herramientas y las traducciones están bajo la [licencia MIT](LICENSE). El juego, sus personajes y su
arte original pertenecen a sus dueños y no están cubiertos por ella.
