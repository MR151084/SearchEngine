# Socket Timeout

A timeout is not always an error, but it is a state that must be handled. A client may fail to connect because the server is not listening. A server may wait too long because the client stopped sending data.

Good network code reports connection refused, timeout, and malformed input separately. A traceback without context is less useful than a controlled error message and a log entry.
