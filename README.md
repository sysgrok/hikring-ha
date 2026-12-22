# hikring for Home Assistant

A Home Assistant integration that tells when someone rings a Hikvision video intercom door station. It talks to the
door station directly, over the same private protocol (TCP port 8000) as Hikvision's own software, but without
Hikvision's SDK, and without a cloud or an MQTT broker.

The protocol side is the [hikring](https://github.com/sysgrok/hikring) Rust crate. This repository has the two
pieces on top of it:

- `custom_components/hikring`: the integration
- `python`: the Python bindings of the crate's client, published on PyPI as `hikring`, which the integration uses

## What you get

One device per door station, with two entities:

- **Ring**: an event entity of the `doorbell` class, with the event type `ring`. Use it in automations.
- **Ringing**: a binary sensor that is on from the ring until the call is answered, rejected or not answered.

Both are unavailable while the door station cannot be reached; the integration logs in again by itself.

## Installation

In Home Assistant 2026.11 or later, add `https://github.com/sysgrok/hikring-ha` as a custom repository of the type
integration in the Marketplace (Settings → Marketplace), then install **hikring** and restart Home Assistant.

Or copy `custom_components/hikring` into the `custom_components` folder of your Home Assistant configuration.

Then add the integration in Settings → Devices & services, with the door station's address, a user (usually `admin`)
and its password.

## Things to know

- The door station locks a user out after a few failed logins. So when a login fails, the integration does not try
  again by itself: Home Assistant asks for the password instead.
- The door station also re-sends old rings, e.g. from the previous day, which differ from new ones only in their time
  stamp, in the door station's local time. The integration ignores rings more than a minute away from the clock. So
  the door station's clock must be right (NTP), and its time zone must be the one of Home Assistant.

## Status

Early. Tested with one door station, a DS-KB8113-IME1 with firmware V2.2.51.

## License

Licensed under either of [Apache License, Version 2.0](LICENSE-APACHE) or [MIT license](LICENSE-MIT) at your option.

This project is not affiliated with or endorsed by Hikvision.
