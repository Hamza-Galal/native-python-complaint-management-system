import threading


class EventPublisher:

    def __init__(self, max_events=1000):
        self.events = []
        self.max_events = max_events
        self._lock = threading.Lock()

    def publish(self, event):
        with self._lock:
            self.events.append(event)
            if len(self.events) > self.max_events:
                del self.events[0]