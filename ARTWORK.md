# Artwork and local inputs

Obtain the Evolvable Eevee Shimeji from [Cachomon's official site](https://cachomon.com/). Keep its creator notices with the pack. The builder preserves both notices in the generated app. Contact the team through [Cachomon's contact form](https://cachomon.com/contact.php).

For the full family, provide this layout to `--art-dir`:

```text
artwork/
  leafeon-art.png
  leafeon-shiny-art.png
  family-src/
    134.png        134-shiny.png
    135.png        135-shiny.png
    136.png        136-shiny.png
    471.png        471-shiny.png
    vap-OS_anime_2.png
```

The portraits are the original-size PNGs in [PokeAPI's official-artwork directory](https://github.com/PokeAPI/sprites/tree/master/sprites/pokemon/other/official-artwork), with shiny portraits in its shiny subdirectory. Leafeon uses 470.png. Vaporeon's side profile comes from [original-series Vaporeon artwork](https://archives.bulbagarden.net/wiki/File:134Vaporeon_OS_anime_2.png). Use the full-resolution source image for each file. These sources are credits and input references, not grants of redistribution rights.

## Earlier pixel-art appearance

The v1.2 personal build included a second appearance using [PokeAPI sprite assets](https://github.com/PokeAPI/sprites). To reproduce that earlier appearance, supply both of these directories under the artwork folder:

- `pixel-icons/` with regular portraits named for each species in lowercase, such as `eevee.png`.
- `poke/` with `<number>-shiny.png` for all nine, and `<number>-normal.gif` and `<number>-shiny.gif` from the animated Black and White directories for each species except Sylveon. Numbers are unpadded National Pokédex numbers. Sylveon uses its portrait with a hop.

The current all-nine release uses the smooth Shimeji appearance.

## Public download and site art

The standalone starter player includes a separately drawn starter Eevee with a cream ruff and brown-tipped ears. Its vector master is `Starter-art.svg`. The included PNGs are in `Starter/`. The meadow, moonlit hill and postage illustrations were drawn for this project. The public player loads the Cachomon pack from a visitor’s own Mac. The personal edition also uses full-body Pokémon Dream World Leafeon artwork sourced through PokeAPI. Pokémon and Eevee belong to their respective rights holders.
