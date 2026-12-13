"""SimulationClock — single master clock for QELHORA (UTC-aware, continuous, drift-free).

Design rules
------------
* The authoritative simulation instant is ONE timezone-aware UTC ``datetime``.
* Local date/time is only a *representation* (UTC + observer time-zone offset).
* Playback is computed from real elapsed monotonic time:

      t_sim = t_anchor + (mono_now - mono_anchor) * S

  Never accumulated per rendered frame, so there is no drift, and the *date is never
  discarded* (no ``hour % 24`` pattern). Crossing local midnight simply advances the date.
* Changing speed / pausing / resuming re-anchors the clock so time stays continuous.
* Every consumer subscribes to the same signals; viewports never own a clock.
"""

from __future__ import annotations

import time as _time
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Optional, Union

from PySide6.QtCore import QObject, Signal

LIVE = "live"
Speed = Union[float, str]


class SimulationClock(QObject):
    time_changed = Signal(object)  # aware UTC datetime
    date_changed = Signal(object)  # local datetime.date
    day_rolled_over = Signal(object, object)  # old local date, new local date (during playback)
    playback_started = Signal()
    playback_paused = Signal()
    playback_stopped = Signal()
    speed_changed = Signal(object)
    simulation_range_changed = Signal(object, object)  # reserved: (start_utc, end_utc)

    def __init__(
        self,
        utc_dt: Optional[datetime] = None,
        tz_offset_hours: float = 7.0,
        monotonic: Callable[[], float] = _time.monotonic,
        utc_now: Optional[Callable[[], datetime]] = None,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._mono = monotonic
        self._utc_now = utc_now or (lambda: datetime.now(timezone.utc))
        self._tz_hours = float(tz_offset_hours)
        self._utc = self._ensure_utc(utc_dt or self._utc_now())
        self._speed: Speed = 1.0
        self._running = False
        self._anchor_utc = self._utc
        self._anchor_mono = self._mono()
        self._start_utc = self._utc  # "Reset to Selected Date" target

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _ensure_utc(dt: datetime) -> datetime:
        if dt.tzinfo is None:
            raise ValueError("SimulationClock requires timezone-aware datetimes (naive datetime rejected).")
        return dt.astimezone(timezone.utc)

    def _tz(self) -> timezone:
        return timezone(timedelta(hours=self._tz_hours))

    # ------------------------------------------------------------------ read-only state
    @property
    def utc(self) -> datetime:
        return self._utc

    @property
    def local(self) -> datetime:
        return self._utc.astimezone(self._tz())

    @property
    def local_date(self) -> date:
        return self.local.date()

    @property
    def tz_offset_hours(self) -> float:
        return self._tz_hours

    @property
    def speed(self) -> Speed:
        return self._speed

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def is_live(self) -> bool:
        return self._speed == LIVE

    # ------------------------------------------------------------------ mutation
    def _reanchor(self) -> None:
        self._anchor_utc = self._utc
        self._anchor_mono = self._mono()

    def _commit(self, new_utc: datetime, rolled: bool = False) -> None:
        old_date = self.local_date
        self._utc = new_utc
        new_date = self.local_date
        self.time_changed.emit(self._utc)
        if new_date != old_date:
            self.date_changed.emit(new_date)
            if rolled:
                self.day_rolled_over.emit(old_date, new_date)

    def set_timezone(self, tz_offset_hours: float) -> None:
        """Change representation time zone; the absolute UTC instant is unchanged."""
        self._tz_hours = float(tz_offset_hours)
        self._reanchor()

    def set_utc(self, utc_dt: datetime, *, as_selected_date: bool = True) -> None:
        self._commit(self._ensure_utc(utc_dt))
        self._reanchor()
        if as_selected_date:
            self._start_utc = self._utc

    def set_local(self, naive_local: datetime, tz_offset_hours: Optional[float] = None, *, as_selected_date: bool = True) -> None:
        if tz_offset_hours is not None:
            self._tz_hours = float(tz_offset_hours)
        aware = naive_local.replace(tzinfo=self._tz())
        self.set_utc(aware, as_selected_date=as_selected_date)

    def step(self, seconds: float) -> None:
        self._commit(self._utc + timedelta(seconds=seconds))
        self._reanchor()

    def step_days(self, days: int) -> None:
        self.step(86400.0 * days)

    def reset_to_selected(self) -> None:
        self._commit(self._start_utc)
        self._reanchor()

    def set_speed(self, speed: Speed) -> None:
        if speed != LIVE:
            speed = float(speed)
        self._reanchor()  # continuity: new speed starts from the current instant
        self._speed = speed
        self.speed_changed.emit(self._speed)

    # ------------------------------------------------------------------ playback
    def play(self) -> None:
        if self._running:
            return
        self._reanchor()
        self._running = True
        self.playback_started.emit()

    def pause(self) -> None:
        if not self._running:
            return
        self.tick()  # fold elapsed real time in before freezing
        self._running = False
        self.playback_paused.emit()

    def stop(self) -> None:
        """Stop playback and keep the current instant (never jumps back to start of day)."""
        was = self._running
        if was:
            self.tick()
        self._running = False
        self.playback_stopped.emit()

    def tick(self) -> datetime:
        """Advance to the instant implied by real elapsed time. Call from a QTimer."""
        if not self._running:
            return self._utc
        if self._speed == LIVE:
            new_utc = self._ensure_utc(self._utc_now())
        else:
            elapsed = max(0.0, self._mono() - self._anchor_mono)
            new_utc = self._anchor_utc + timedelta(seconds=elapsed * float(self._speed))
        if new_utc != self._utc:
            self._commit(new_utc, rolled=True)
        return self._utc
