import datetime
from typing import final

class LoginError(Exception):
    """The login failed after the password was used, e.g. because it is wrong.

    Do not try again in a loop: the door station locks the user out after a few failed logins.
    """

@final
class DoorStation:
    """A door station, and how to log in to it.

    `host` is its IP address or host name. `time_zone` is its IANA time zone, e.g. "Europe/Berlin";
    by default the one of this host. Its alarms carry its local time, which tells live alarms from replays.
    """

    def __init__(self, host: str, user: str, password: str, time_zone: str | None = None) -> None: ...
    def check_login(self) -> str:
        """Logs in once and returns the serial number, e.g. to check the user and the password.

        Raises `LoginError` when the login failed after the password was used, `ConnectionError` otherwise.
        """
    def events(self) -> Events:
        """Logs in, arms the alarm channel and reports the calls, see `Events`"""

@final
class Events:
    """The events of a door station, as a blocking iterator of `Event`.

    It logs in, arms the alarm channel and keeps the session alive. When the door station cannot be reached or the
    alarm channel is lost, it reports `Event.Offline` and tries again after a delay. It drops the old alarms the
    door station re-sends.

    It raises `LoginError` when the login failed after the password was used, and then ends, since trying again
    could make the door station lock the user out. `stop()` ends it from another thread.
    """

    def __iter__(self) -> Events: ...
    def __next__(self) -> Event: ...
    def stop(self) -> None:
        """Ends the iteration, also from another thread.

        At the latest when a connection attempt in progress times out (10 s).
        """

class Event:
    """An event of a door station. `time` is the local time of the door station."""

    @final
    class Online(Event):
        """Logged in and armed"""

        __match_args__ = ("serial",)
        @property
        def serial(self) -> str: ...
        def __init__(self, serial: str) -> None: ...

    @final
    class Offline(Event):
        """The door station cannot be reached, or the alarm channel was lost; `Events` tries again after a delay"""

        __match_args__ = ("reason",)
        @property
        def reason(self) -> str: ...
        def __init__(self, reason: str) -> None: ...

    @final
    class Ringing(Event):
        """The call button was pressed"""

        __match_args__ = ("time",)
        @property
        def time(self) -> datetime.datetime: ...
        def __init__(self, time: datetime.datetime) -> None: ...

    @final
    class RingingStopped(Event):
        """The call ended: answered, rejected or not answered"""

        __match_args__ = ("time",)
        @property
        def time(self) -> datetime.datetime: ...
        def __init__(self, time: datetime.datetime) -> None: ...
