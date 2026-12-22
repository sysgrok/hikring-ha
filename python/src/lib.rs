//! Python bindings of the blocking client

use std::sync::{Mutex, PoisonError};

use pyo3::create_exception;
use pyo3::exceptions::{PyConnectionError, PyException, PyValueError};
use pyo3::prelude::*;
use pyo3::types::PyDateTime;

use hikring::client::{self, ClientError, Step, Stopper};
use hikring::DeviceTime;

create_exception!(
    hikring,
    LoginError,
    PyException,
    "The login failed after the password was used, e.g. because it is wrong. \
     Do not try again in a loop: the door station locks the user out after a few failed logins."
);

/// A door station, and how to log in to it.
///
/// `host` is its IP address or host name. `time_zone` is its IANA time zone, e.g. "Europe/Berlin";
/// by default the one of this host. Its alarms carry its local time, which tells live alarms from replays.
#[pyclass(frozen, module = "hikring")]
struct DoorStation(client::DoorStation);

#[pymethods]
impl DoorStation {
    #[new]
    #[pyo3(signature = (host, user, password, time_zone = None))]
    fn new(
        host: String,
        user: String,
        password: String,
        time_zone: Option<&str>,
    ) -> PyResult<Self> {
        let mut station = client::DoorStation::new(host, user, password);
        if let Some(name) = time_zone {
            let time_zone =
                jiff::tz::TimeZone::get(name).map_err(|e| PyValueError::new_err(e.to_string()))?;
            station = station.with_time_zone(time_zone);
        }

        Ok(Self(station))
    }

    /// Logs in once and returns the serial number, e.g. to check the user and the password.
    ///
    /// Raises `LoginError` when the login failed after the password was used, `ConnectionError` otherwise.
    fn check_login(&self, py: Python<'_>) -> PyResult<String> {
        py.detach(|| self.0.check_login()).map_err(to_py_err)
    }

    /// Logs in, arms the alarm channel and reports the calls, see `Events`
    fn events(&self) -> Events {
        let events = self.0.clone().events();

        Events {
            stopper: events.stopper(),
            events: Mutex::new(events),
        }
    }
}

/// The events of a door station, as a blocking iterator of `Event`.
///
/// It logs in, arms the alarm channel and keeps the session alive. When the door station cannot be reached or the
/// alarm channel is lost, it reports `Event.Offline` and tries again after a delay. It drops the old alarms the
/// door station re-sends.
///
/// It raises `LoginError` when the login failed after the password was used, and then ends, since trying again
/// could make the door station lock the user out. `stop()` ends it from another thread.
#[pyclass(frozen, module = "hikring")]
struct Events {
    events: Mutex<client::Events>,
    stopper: Stopper,
}

#[pymethods]
impl Events {
    fn __iter__(slf: PyRef<'_, Self>) -> PyRef<'_, Self> {
        slf
    }

    fn __next__(&self, py: Python<'_>) -> PyResult<Option<Event>> {
        loop {
            let step = py.detach(|| {
                self.events
                    .lock()
                    .unwrap_or_else(PoisonError::into_inner)
                    .step()
            });

            match step {
                Step::Event(event) => break Event::new(py, event).map(Some),
                // The door station sends something every few seconds, so Ctrl-C works
                Step::Idle => py.check_signals()?,
                Step::Failed(e) => break Err(to_py_err(e)),
                Step::End => break Ok(None),
            }
        }
    }

    /// Ends the iteration, also from another thread.
    /// At the latest when a connection attempt in progress times out (10 s).
    fn stop(&self) {
        self.stopper.stop();
    }
}

/// An event of a door station. `time` is the local time of the door station.
#[pyclass(frozen, module = "hikring")]
enum Event {
    /// Logged in and armed
    Online { serial: String },
    /// The door station cannot be reached, or the alarm channel was lost; `Events` tries again after a delay
    Offline { reason: String },
    /// The call button was pressed
    Ringing { time: Py<PyDateTime> },
    /// The call ended: answered, rejected or not answered
    RingingStopped { time: Py<PyDateTime> },
}

#[pymethods]
impl Event {
    fn __repr__(&self, py: Python<'_>) -> String {
        match self {
            Self::Online { serial } => format!("Event.Online(serial={serial:?})"),
            Self::Offline { reason } => format!("Event.Offline(reason={reason:?})"),
            Self::Ringing { time } => format!("Event.Ringing(time={})", time.bind(py)),
            Self::RingingStopped { time } => {
                format!("Event.RingingStopped(time={})", time.bind(py))
            }
        }
    }
}

impl Event {
    fn new(py: Python<'_>, event: client::Event) -> PyResult<Self> {
        Ok(match event {
            client::Event::Online(serial) => Self::Online { serial },
            client::Event::Offline(e) => Self::Offline {
                reason: e.to_string(),
            },
            client::Event::Ringing(time) => Self::Ringing {
                time: datetime(py, time)?,
            },
            client::Event::RingingStopped(time) => Self::RingingStopped {
                time: datetime(py, time)?,
            },
        })
    }
}

fn datetime(py: Python<'_>, time: DeviceTime) -> PyResult<Py<PyDateTime>> {
    PyDateTime::new(
        py,
        time.year.into(),
        time.month,
        time.day,
        time.hour,
        time.minute,
        time.second,
        0,
        None,
    )
    .map(Bound::unbind)
}

fn to_py_err(e: ClientError) -> PyErr {
    match e {
        ClientError::Login(_) => LoginError::new_err(e.to_string()),
        _ => PyConnectionError::new_err(e.to_string()),
    }
}

/// Calls of Hikvision video intercom door stations, without Hikvision's SDK
#[pymodule]
#[pyo3(name = "hikring")]
fn hikring_py(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<DoorStation>()?;
    m.add_class::<Events>()?;
    m.add_class::<Event>()?;
    m.add("LoginError", m.py().get_type::<LoginError>())?;
    Ok(())
}
