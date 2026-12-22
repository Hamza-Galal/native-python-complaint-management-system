import logging
import threading

from exceptions.event_publishing_exception import EventPublishingException

logger = logging.getLogger("cms.events")


class EventPublisher:
    """Keeps a bounded history of published events and notifies the
    listeners registered for each event class.

    A failing listener is logged (as an EventPublishingException) and never
    breaks the request that published the event."""

    def __init__(self, max_events=1000):
        self.events = []
        self.max_events = max_events
        self._lock = threading.Lock()
        self._listeners = {}

    def subscribe(self, event_class, listener):
        with self._lock:
            self._listeners.setdefault(event_class, []).append(listener)

    def publish(self, event):
        with self._lock:
            self.events.append(event)
            if len(self.events) > self.max_events:
                del self.events[0]
        self.notify(event)

    def notify(self, event):
        """Call the listeners only (the event is not added to the history)."""
        with self._lock:
            listeners = list(self._listeners.get(type(event), []))

        for listener in listeners:
            try:
                listener(event)
            except Exception as exception:
                error = EventPublishingException(
                    f"{getattr(listener, '__qualname__', listener)} failed "
                    f"for {type(event).__name__}: {exception}"
                )
                logger.error(error.message)
