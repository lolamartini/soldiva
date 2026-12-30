<p align="center"><img src="web/soldiva.svg" alt="" width="120"></p>

# Soldiva

An electronics workbench that carries a product from first circuit to factory files, and shows what every change does to the finished thing. It runs on your own computer, in the browser, and sends nothing anywhere unless you connect an AI app.

> [!CAUTION]
> **Soldiva is an early experiment. No hardware designed with it has been built and tested yet.**
>
> Its simulations can be wrong, and passing every check does not make a design safe. Treat anything you make with it as an unproven prototype that could overheat, catch fire, crash, or hurt someone. Build and test it with extreme caution.
>
> - **Get it reviewed.** Have a qualified electronics engineer check the design before you order it. Build one before you build more.
> - **First power-up:** use a current-limited bench supply, not a battery. Stay with it, and cut the power if anything gets hot, smells, or draws more current than expected.
> - **Lithium batteries can catch fire.** Use protected cells and the right charger, and never leave one charging alone.
> - **Drones:** take the propellers off for all bench work. Make first flights low and far from people, and follow your local rules.
> - **Headsets and glasses:** do not wear one until its battery, heat, and light output have been measured and found safe.
> - **Never** use a design from here for mains voltage, medical equipment, or anything else where a fault could injure someone.
>
> You build at your own risk. Soldiva comes without any warranty.

![The survey drone, partly taken apart in the Aircraft view](docs/drone.jpg)

![The acoustic levitator: six beads held up by sound turn in a double helix, with the simulated sound around them](docs/levitator.jpg)

![The AR glasses, pulled apart in the Assembly view with every part named](docs/glasses-apart.jpg)

Click a picture to see it full size.

## Start

You need [Python](https://www.python.org/downloads/) 3.8 or newer and a current browser. There are no packages to install and no build step.

```sh
git clone https://github.com/lolamartini/soldiva
```

- **Windows:** double-click `Start Soldiva.bat`.
- **macOS and Linux:** run `sh start.sh`. It has only been tested on Windows so far.

The browser opens by itself. Close the black window to stop. Your projects are saved as you work in the folder `SoldivaData` in your home folder (`SolderbirdData` if you used it under its earlier name, Solderbird), with earlier versions kept.

## Ten minutes with the drone

1. **Aircraft.** Drag the propeller size or battery. Hover time, weight, thrust, and cost move along the bottom, and each change says what it did. *Size it from a mission* searches thousands of builds for you. *Range* weighs the battery against the radio links, and *Frame* says whether any two parts share the same space.
2. **Schematic.** Drag from pin to pin to connect. *Add a part* also holds ready-made circuits, and *Make a part* turns a pasted datasheet pin table into a symbol and a land pattern. *Print* lays the drawing out on A4 sheets. Select one part and *What it does here* explains its job in your circuit, with the numbers worked out.
3. **Board.** Press *Route the board*. Then switch from Copper to Heat, Current, Return, or Noise to see what the copper is doing.
4. **Bench.** Real circuits taken from the board: battery plug-in, converter stability, supply impedance, fast signals. Turn the values, or simulate 100 builds with real tolerances.
5. **Flight.** Press Fly. The boards heat up, the battery sags, and the camera sees the ground through your lens. *Pictures* shows whether the survey photos overlap and stay sharp, and can set the flight up for your camera.
6. **What if.** Every part is broken in turn, to show which single failures would bring the aircraft down. Any of them can be flown.
7. **Make.** Gerbers, drills, parts list, placement list, KiCad board, netlist, STEP models for mechanical CAD (each board, the whole aircraft, the whole headset), frame plates, wiring, and a pin header for the firmware, as one package. *Firmware pin map* also writes a board file for the open-source Betaflight flight firmware and an entry for the AM32 motor firmware (not compiled or flown here). *Build it* is an illustrated guide from bare plates to first flight, with a shopping list. *Panel* puts several boards on one sheet with snap-off tabs, and *Solder by hand* walks you through a board part by part.

Press Ctrl K to find any part, net, or command.

![The drone's flight controller in the Schematic view](docs/schematic.jpg)

![The same circuit in the Board view: front copper in pink, back copper in blue, pads in gold](docs/board.jpg)

## The physics behind the figures

Press *Physics* at the top, or *How this is worked out* next to a figure. The document derives every model, says what it assumes, and compares it with textbook answers, published data, and measurements. The comparisons run on your computer as you read. It works offline and prints to PDF.

## Things that float: an acoustic levitator

![The underside of the levitator's base board, with its processor, drivers, and power](docs/levitator-board.jpg)

Click the project name, then *Wisp levitator*. Two round circuit boards face each other, each with 37 small ultrasonic speakers. Where their sound meets it leaves quiet spots that can hold a foam bead in mid-air, and shifting the timing of the speakers moves the bead.

1. **Levitate** simulates the sound and the beads. Pick a pattern, drag the speed until a bead falls, or click a speaker to break it. The colored slice shows where the sound is loud. The light trails are only drawn: real beads leave none.
2. **Schematic, Board, Assembly, Bench**, and **Make** work as for the drone. Make adds a build guide, a shopping list, and a file with the speaker timings for one lap of the pattern.

It has never been built, and the firmware is not written: only the timing file is. It is also loud, though you cannot hear it. The model puts it at about 105 dB half a meter away, above the 100 dB limit that has been recommended for the public. The build guide says how far away to stay.

## A pair of AR glasses, from optics to factory

![The finished AR glasses in the Assembly view](docs/glasses.jpg)

Click the project name, then *Vesper AR glasses*. It holds two routed boards (processor, Bluetooth, charging, and power in the temple; head motion, room light, and both displays in the bridge), a five-element projector lens designed in PolarTrace, and the finished glasses around them. In Make, *Flex cable* draws the cable between the boards with its factory files, and *Build it* is the build guide. The bridge board is marked *do not order yet* until you have the display maker's drawing.

1. **Headset** shows what you would see through them, down to the pixels. Drag the battery or brightness and watch weight and running time.
2. **Projector lens and PolarTrace**, in the Optics panel, checks or improves the lens in PolarTrace and brings it back. *Save as a PolarTrace file* writes the lens with what the glasses need from it, and any PolarTrace design can be opened here.
3. **Schematic, Board, Assembly, Bench, What if**, and **Make** work as for the drone. **Assembly** opens on the finished glasses in 3D: look inside, pull them apart, follow the light, change the color, add a lens tint (they start clear), and see whether everything fits. Make also writes a STEP model of the whole glasses with their frame and the pin header for the ESP32-S3.

## Lens design with PolarTrace (optional)

[PolarTrace](https://github.com/lolamartini/polartrace) is separate software for lens design. Soldiva can hand it a lens, let it measure or improve it, and take it back. **Everything else works without it**: Soldiva traces lenses itself and opens PolarTrace and ZMX files on its own.

1. Clone it next to the Soldiva folder, and build its engine once. That needs [Rust](https://rustup.rs).

   ```sh
   git clone https://github.com/lolamartini/polartrace
   cd polartrace
   cargo build --release
   ```

2. That is all if the two folders sit side by side. If PolarTrace is somewhere else, press Ctrl K, type *Link PolarTrace*, and paste its folder. The panel also says what is missing.

An AI agent can do the same with the `link_polartrace` tool.

## Working with an AI app

Soldiva speaks MCP, so Claude or another AI app can read and change the project you have open. Every change shows at once and changes to the design can be undone. For Claude Code, run this with your own path:

```sh
claude mcp add soldiva --scope user -- python "/path/to/soldiva/mcp_server.py"
```

Or press Ctrl K and type *Connect an AI app* for the command with the right paths filled in, and the settings for other apps. The first request opens Soldiva if it is not running.

Its 35 tools cover projects and their earlier versions, circuits, ready-made blocks, new parts from a datasheet, placement and routing, copper by hand, rule checks, bench tests, any SPICE netlist, heat, noise, and voltage drop, single failures, the drone's mission, the headset, the levitator, lenses, and the factory package. What the AI app reads goes to whoever runs that AI.

People who want to set PolarTrace's start command themselves can write a `mcp-servers.json` in the Soldiva folder, in the usual `mcpServers` format. Git ignores it.

## Bringing in your own work

- **KiCad boards** (`.kicad_pcb`): drop the file on the window. Two or four copper layers.
- **KiCad land patterns** (`.kicad_mod`): in *Make a part*.
- **Lenses** (PolarTrace designs, sequential `.zmx`, or a table of surfaces): on the drone's camera or the headset's optics.

## Check these before you spend money

- The seven built-in boards are examples and have never been built. Have an engineer review them, and order the fewest you can.
- Prices, motors, propellers, batteries, displays, and lenses are typical figures for their class, not quotes or measurements.
- The radio noise figure is an estimate, good to about 10 dB. It does not replace a test lab.
- Look at the assembler's placement preview for turned or flipped parts before you approve an order.
- On the AR glasses, the order of the display connector's pins is a placeholder. Match it to the display maker's drawing before you order.
- The levitator's sound is worked out from datasheet and published figures, not measured. Its speakers are listed as not for new designs, so check that you can buy them first.
- Match land patterns with the maker's drawing for the exact order code you buy.
- STEP files are checked here for closed solids and correct volumes, but have not been opened in a CAD program. Parts are simple boxes at their real size and height.
- Radio ranges assume open ground and typical hobby links. Trees and buildings shorten them a lot.
- KiCad files follow the published format and survive a round trip here, but have not been opened in KiCad itself.

## Self-check

`tests.html` compares the simulators and exporters with known answers, published data, and each other, and names the source of each published value. Start the server and open <http://localhost:7325/tests.html>.

`python -m unittest test_links` checks how PolarTrace is found. For work on the code, start with [CLAUDE.md](CLAUDE.md).

## License

Soldiva is licensed under either of

- the Apache License, Version 2.0 ([LICENSE-APACHE](LICENSE-APACHE)), or
- the MIT license ([LICENSE-MIT](LICENSE-MIT)),

at your option. Both allow commercial and research use, modification, and redistribution, and both come without warranty.

Unless you explicitly state otherwise, any contribution you intentionally submit for inclusion in this work, as defined in the Apache-2.0 license, is dual licensed as above, without any additional terms or conditions.
