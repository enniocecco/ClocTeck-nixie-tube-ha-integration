# ClocTeck Nixie Tube Clock — Home Assistant Integration

Custom integration for [Home Assistant](https://www.home-assistant.io/) to control ClocTeck Nixie Tube clocks (model CT-001) over your local network.

## Features

- **All Tubes light** — control brightness and HS color for all tubes at once
- **Individual Tube lights** (×5) — set color per tube independently
- **Effect Mode select** — switch between Custom, Rainbow Gradient, Breathing Gradient, Flowing Gradient, and Test modes
- **Local polling** — state updates every 30 seconds via `GET /config`

## Installation

### HACS (recommended)

1. Open HACS in Home Assistant
2. Go to **Integrations** → **⋮** → **Custom repositories**
3. Add this repository URL and select **Integration** as the category
4. Search for "ClocTeck" and install
5. Restart Home Assistant

### Manual

1. Copy the `custom_components/clocteck/` folder into your Home Assistant `config/custom_components/` directory
2. Restart Home Assistant

## Setup

1. Go to **Settings** → **Devices & Services** → **Add Integration**
2. Search for **ClocTeck Nixie Tube Clock**
3. Enter the IP address of your clock
4. Done — the device will appear with 6 light entities + 1 select entity

## Entities

| Entity      | Type   | Description                                                                        |
| ----------- | ------ | ---------------------------------------------------------------------------------- |
| All Tubes   | Light  | Brightness + HS color for all tubes (uses `t=1`)                                   |
| Tube 1–5    | Light  | Individual tube HS color (uses `t=2..6`)                                           |
| Effect Mode | Select | LED mode: Custom / Rainbow Gradient / Breathing Gradient / Flowing Gradient / Test |

## API Endpoints Used

| Endpoint                 | Method | Description                   |
| ------------------------ | ------ | ----------------------------- |
| `/config`                | GET    | Read full device state (JSON) |
| `/tubecolor?t=&h=&s=&v=` | GET    | Set tube color (HSV)          |
| `/mode?m=&s=1`           | GET    | Set effect mode               |

## License

MIT
