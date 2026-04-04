"""Constants for the ClocTeck Nixie Tube integration."""

DOMAIN = "clocteck"

CONF_HOST = "host"

DEFAULT_PORT = 80
DEFAULT_SCAN_INTERVAL = 30

NUM_TUBES = 5

# Tube index mapping:
# t=1 → all tubes simultaneously
# t=2..6 → individual tubes 1..5
TUBE_ALL = 1
TUBE_OFFSET = 2  # tube N uses t = N + TUBE_OFFSET - 1 (i.e. tube 1 → t=2)

# Mode mapping: API value → display name
MODE_MAP: dict[int, str] = {
    1: "Custom",
    2: "Rainbow Gradient",
    3: "Breathing Gradient",
    4: "Flowing Gradient",
    5: "Test",
}

# Reverse: display name → API value
MODE_REVERSE_MAP: dict[str, int] = {v: k for k, v in MODE_MAP.items()}

# Device brightness range (from /config "light" field)
DEVICE_BRIGHTNESS_MAX = 254

# Tube color value range (v param in /tubecolor)
DEVICE_COLOR_VALUE_MAX = 100

# Device saturation range (s param in /tubecolor and s1-s6 in /config)
DEVICE_SATURATION_MAX = 255
