# Storage Latency

Disk latency affects build time, log processing, and index construction. Sequential reads behave differently from many small random reads. An indexing program that scans thousands of small files may be limited by file system overhead rather than CPU.

Recording file count, total bytes, and elapsed indexing time helps explain search engine performance.
