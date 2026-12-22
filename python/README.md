# hikring

Tells when someone rings a Hikvision video intercom door station. It talks to the door station directly, over the
same private protocol (TCP port 8000) as Hikvision's own software, but without Hikvision's SDK.

These are the Python bindings of the blocking client of the [hikring](https://github.com/sysgrok/hikring) Rust
crate. They are made for the [Home Assistant integration](https://github.com/sysgrok/hikring-ha), and work in any
Python program.

## Example

```python
import hikring

station = hikring.DoorStation("192.0.2.10", "admin", "password")

for event in station.events():
    match event:
        case hikring.Event.Online(serial=serial):
            print(f"logged in to {serial}, waiting for calls")
        case hikring.Event.Offline(reason=reason):
            print(f"offline: {reason}")
        case hikring.Event.Ringing(time=time):
            print(f"RINGING at {time}")
        case hikring.Event.RingingStopped(time=time):
            print(f"ringing stopped at {time}")
```

`events()` logs in, arms the alarm channel and keeps the session alive. When the door station cannot be reached or
the alarm channel is lost, it reports `Event.Offline` and tries again after a delay. The iteration blocks without
holding the GIL, so it can run in its own thread; `stop()` on the iterator ends it from another thread.

`check_login()` logs in once and returns the serial number, e.g. to check the user and the password.

## Things to know

- The door station locks a user out after a few failed logins. So a login that fails after the password was used
  raises `LoginError` and ends the iteration. Don't retry it in a loop.
- The door station also re-sends old rings, e.g. from the previous day, which differ from new ones only in their time
  stamp, in the door station's local time. The iteration drops rings more than a minute away from the clock. So the
  door station's clock must be right (NTP), and `DoorStation` must know its time zone (`time_zone`, by default the
  one of this host).

## Status

Early. Tested with one door station, a DS-KB8113-IME1 with firmware V2.2.51.

## License

Licensed under either of Apache License, Version 2.0 or MIT license at your option.

This project is not affiliated with or endorsed by Hikvision. The protocol was reverse engineered for
interoperability.
