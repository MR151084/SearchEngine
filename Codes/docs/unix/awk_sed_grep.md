# grep, sed, awk

grep selects lines. sed edits streams. awk parses records and fields. None of these tools is a magic replacement for understanding the data contract.

When a log line uses key=value fields, the order of fields may not be the same as the order of columns in the final CSV. The parser should extract values by key and then write the output columns in a fixed order.
