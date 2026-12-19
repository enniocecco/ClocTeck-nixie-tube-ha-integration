# ClocTeck Nixie Tube Clock for Home Assistant

Control a ClocTeck nixie tube clock (model CT-001) from [Home Assistant](https://www.home-assistant.io/): color and brightness of the tubes, and the light effect. It talks to the clock over your local network, with no cloud account.

I have one of these clocks and wanted it in Home Assistant with the other lights. This is a personal project: it is not made, endorsed or supported by ClocTeck.

## What you get

| Entity      | Type   | What it does                                                              |
| ----------- | ------ | ------------------------------------------------------------------------- |
| All Tubes   | Light  | Color and brightness of the whole clock                                   |
| Tube 1–5    | Light  | Color and brightness of one tube                                          |
| Effect Mode | Select | Custom, Rainbow Gradient, Breathing Gradient, Flowing Gradient or Test    |

## Install

You need Home Assistant 2025.1.4 or newer.

**With HACS.** The integration is not in the HACS store, so add it as a custom repository:

1. In HACS, open the **⋮** menu and choose **Custom repositories**
2. Paste `https://github.com/enniocecco/ClocTeck-nixie-tube-ha-integration`, choose type **Integration** and add it
3. Search for "ClocTeck", download it and restart Home Assistant

**By hand.** Copy `custom_components/clocteck/` into the `custom_components/` folder of your Home Assistant configuration and restart.

Then go to **Settings → Devices & services → Add integration**, search for "ClocTeck" and enter the IP address of the clock.

If the clock gets a new address, use **Reconfigure** in the menu of the integration. Removing it and adding it again would lose names, areas and history.

## How it works

The clock has a small HTTP interface. The integration uses three calls:

| Call                         | Purpose                                                                  |
| ---------------------------- | ------------------------------------------------------------------------ |
| `GET /config`                | Read the state, as JSON                                                  |
| `GET /tubecolor?t=&h=&s=&v=` | Set hue (0–360), saturation (0–255) and brightness (0–100); `t=1` is all tubes, `t=2..6` are tubes 1–5 |
| `GET /mode?m=&s=1`           | Set the effect (1–5)                                                     |

I worked them out by watching the calls made by the clock's built-in web app. So this is not an official or complete description of the interface, only the part the integration needs.

`api.py` makes the calls, `coordinator.py` reads the state every 30 seconds and after each command, `light.py` and `select.py` turn it into entities.

## Choices and limits

- **Brightness of a single tube is remembered, not read.** `/config` reports one brightness for the whole clock. The integration keeps the last value it sent to each tube, until a command for all tubes or a different overall brightness makes it stale. A restart of Home Assistant forgets it.
- **The clock cannot be recognised by itself.** `/config` has no serial number or MAC address, so the integration knows a clock only by its address. That is why Reconfigure exists.
- **`/config` has a password field.** The integration drops it as soon as it arrives and never writes the clock's replies to the log. The traffic itself is plain HTTP without login: keep the clock on a network you trust.
- **Tested against a fake.** The automated tests check what the integration sends and how it reads the replies. They cannot tell how a different firmware behaves. Version 1.1.0 was also tried by hand on a real CT-001.

## Run the tests

With Python 3.14:

```sh
python3.14 -m venv .venv
.venv/bin/pip install -r requirements_test.txt
.venv/bin/python -m pytest
```

No clock needed: [`tests/fake_clock.py`](tests/fake_clock.py) is a small HTTP server that stands in for it. `requirements_test_min.txt` does the same on the oldest supported Home Assistant, with Python 3.13.

## License

[MIT](LICENSE). Made by [Ennio Cecco](https://www.enniocecco.it).
