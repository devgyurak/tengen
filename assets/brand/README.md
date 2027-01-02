# The logo of Tengen

The lines of the board form a T, and the point where they meet is open: the next move is yours. Tengen is the name of the centre point of the board, and it is the centre of the mark. On light ground the open point reads as a white stone, on dark ground as a black one.

[The board](board/tengen-brand-board.html) shows the logo in use. Open it in a browser. Its pages and slogan are examples.

## Which file

| For | File |
| --- | --- |
| Most places: beside the name | `svg/tengen-horizontal-*.svg` |
| Square or tall places | `svg/tengen-stacked-*.svg` |
| Where the name is already there | `svg/tengen-symbol-*.svg` |
| The symbol below 24 pixels | `svg/tengen-symbol-small-*.svg` |
| The name alone | `svg/tengen-wordmark-*.svg` |
| macOS | `app-icon/tengen.icns`, or `tengen-app-icon-1024.png` |
| A website | everything in `web/`, with the lines of `web/head-snippet.html` |

Each comes in four colours:

| Ending | Use |
| --- | --- |
| `ink` | On light ground. The first choice |
| `on-dark` | On dark ground: symbol in Kaya, name in Paper |
| `black`, `white` | Where only one colour can be printed |

Take the SVG where you can. `png/` holds the same versions with a transparent ground, apart from the small symbol.

## Colours

| Name | HEX | RGB | CMYK, calculated |
| --- | --- | --- | --- |
| Ink | `#1F1D1A` | 31 29 26 | 0 6 16 88 |
| Kaya, the wood of the board in the app | `#E0B870` | 224 184 112 | 0 18 50 12 |
| Paper | `#F2EEE6` | 242 238 230 | 0 2 5 5 |

- Kaya on Ink has a contrast of 9.0 : 1, and Ink on white 16.8 : 1. Kaya on white has only 1.9 : 1, so do not use it there.
- The logo does not use orange. In the app that colour means that something needs the user.
- The CMYK values are not proofed. Ask the printer for a proof, and for a spot colour if the wood has to match.

## Space and size

- Keep a quarter of the height of the symbol free on all sides. That is the radius of the open point. The files hold less than this.
- Smallest sizes on a screen: symbol 24 pixels, small symbol 16, horizontal logo 96 wide, stacked logo 72 wide.
- The symbol lies on a grid of 16 units in 256: lines 2, point 7, corners 3. The letters beside it are as thick as its lines.
- In `on-dark` and `white` the lines are slightly wider and the letters thinner, because light shapes look heavier. Do not recolour `ink` instead.

## Please do not

- turn, stretch or outline it, or add shadows and gradients
- fill the open point, or put another stone on it
- change the distance or the size of symbol and name
- type the name in a font: the letters are drawn
- place it on a restless picture without a calm area behind it

## Changing it

The SVG files are the source; every PNG, `.ico` and `.icns` is rendered from them. After a change render them again, at 16 and 32 pixels from `web/favicon.svg` and `app-icon/tengen-app-icon-small.svg`.

Nobody has searched the trademark registers for similar marks yet. Do that before the release.
