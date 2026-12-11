![Eevee Friends — desktop companions for macOS](docs/meadow.png)

# Eevee Friends

A native Mac menu-bar app for the Eevee family. Drag a pet to another spot and it pads back to the bottom of your screen. Right-click for a trick, or leave the family to wander, sit, and play on its own.

[![Download Eevee Friends for Mac](docs/download.svg)](https://github.com/shamilahfaria/eevee-friends/releases/latest/download/Eevee-Friends-macOS.zip)

**macOS 12 or later · Apple Silicon and Intel.** Unzip the download and open **Eevee Friends**. An original illustrated starter Eevee appears on your desktop. The app is ad-hoc signed and has not been notarized by Apple.

[Watch Eevee in the wildflower meadow](https://shamilahfaria.github.io/eevee-friends/#film) · [Visit the meadow splash page](https://shamilahfaria.github.io/eevee-friends/) · [Release notes](https://github.com/shamilahfaria/eevee-friends/releases/latest) · [Artist credits](ARTWORK.md)

### Add the original companions

Get the **Evolvable Eevee Shimeji** pack from [Cachomon](https://cachomon.com/), extract it, then open the **🐾 menu → Choose Shimeji pack…** and select the folder containing `img`. Keep that folder on your Mac. This adds the pack’s Eevee, Espeon, Sylveon, Umbreon and variants.

The personal nine-pet edition includes original and adapted drawings by other artists. Public distribution of that bundle is pending permission. The following table describes tricks from the personal edition.

## Meet the family

| Companion | Its little trick |
| --- | --- |
| Eevee | Waves hello with both front paws. |
| Vaporeon | Blows a bubble and watches it drift past its nose. |
| Jolteon | Braces its paws and sends a Thunderbolt into a tiny cloud. |
| Flareon | Breathes a curling flame and watches the ember rise. |
| Espeon | Lifts a berry with its psychic gaze. |
| Umbreon | Lights up its rings. |
| Leafeon | Crouches to blow a fallen leaf into a tumbling arc. |
| Glaceon | Follows a snow crystal until it lands on its nose. |
| Sylveon | Hops, turns, and gives its tail a wiggle. |

## Build on a Mac

You need Xcode Command Line Tools, Python 3.10 or later, and a locally extracted copy of the **Evolvable Eevee Shimeji** pack from Cachomon. The current public pack supplies Eevee, Espeon, Sylveon, and Umbreon, including variants.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python build.py "/path/to/0133 - Evolvable Eevee Shimeji"
open "build/Eevee Friends.app"
```

To build the complete nine-pet version, supply the additional illustrations listed in [Artwork and credits](ARTWORK.md) and run the builder with `--art-dir "/path/to/artwork"`. Choose a new output path with `--output` if a previous build already exists. The builder reads your local art, generates the animations, and checks the sprites before returning the app. Build products stay on your Mac.

## On your desktop

The **🐾 menu** adds pets or quits the app. Drag a pet to move it, or right-click to run, rest, play, or dismiss it. Right-click Eevee to choose an available evolution. The full build also includes shiny variants.

## For the artists

The original smooth Eevee, Espeon, Sylveon, and Umbreon drawings come from the Cachomon team. The other five companions combine Pokémon illustrations with adapted body poses and animation timing, including motion based on the team's Espeon. The project adds macOS playback, elemental effects, and separately articulated features such as Glaceon's side locks.

I would like to discuss permission for a free Mac app download and previews showing both the original and adapted artwork. I welcome guidance on credit, which material may be shared, and any conditions the artists would like observed. Pokémon belongs to its respective rights holders. This is an independent fan project.
