# Drone telemetry replay

I started this project in EECS 195 at UC Irvine. My part of the team project was the Orange Pi setup and telemetry software. I wanted a way to check the data path even when I couldn't connect to the board.

This version generates ten synthetic samples and sends each one as three MAVLink 2 packets over localhost UDP. A small Python relay forwards the packets to a receiver, which decodes them and prints a JSON report. The demo runs on a laptop without hardware or API credentials.

## Try it

With Python 3.12 in a virtual environment, run

```sh
python -m pip install -r requirements.txt
python drone_monitor.py
python -m unittest -v
```

The sample run produces

```json
{
  "messages": {
    "HEARTBEAT": 10,
    "GLOBAL_POSITION_INT": 10,
    "BATTERY_STATUS": 10
  },
  "peak_relative_altitude_m": 2.9,
  "minimum_battery_pct": 55,
  "unknown_battery_readings": 0
}
```

## What the tests check

A heartbeat tells me a packet arrived. I also wanted to know whether the relay preserved every packet. [The replay test](test_telemetry.py) compares all 30 frames byte for byte and checks their sequence numbers. Comparing bytes avoids a quirk where PyMAVLink can represent the same array as a tuple before encoding and a list after decoding.

The battery summary has a separate edge case. A reading of -1 means the estimate is missing. Counting it as zero would make a missing reading look like an empty battery. [The summary](telemetry.py) tracks missing readings separately and returns null if it has no usable estimate.

## Optional text summary

[The ZotGPT adapter](zotgpt_drone_agent.py) sends only the aggregate report to a configured model. It leaves the calculations in Python. The tests use a mock client. A live gateway call hasn't been verified in this version.

To try it with an authorized ZotGPT account, install the optional dependencies from requirements-ai.txt and set ZOTGPT_API_KEY, ZOTGPT_BASE_URL and ZOTGPT_MODEL locally. Use the trusted HTTPS gateway provided by your institution. Running `python zotgpt_drone_agent.py` makes one external request.

## Scope

The original class scripts checked heartbeats, routing and battery data separately. This follow-up combines those checks in one repeatable simulation. It processes packets sequentially, so it doesn't measure network performance under load. It sends no flight commands and hasn't been validated against a physical flight controller.
