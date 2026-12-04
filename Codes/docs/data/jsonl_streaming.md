# JSONL Streaming

JSONL stores one JSON object per line. It is practical for event streams because a collector can append one record at a time and an analyzer can process the file line by line.

The newline is part of the message boundary. This matters when messages are transmitted over TCP because TCP is a byte stream and does not preserve application-level message boundaries.
