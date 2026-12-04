# Debugging a Crash

A crash report should contain more than the word segmentation fault. A meaningful debugging trace includes the input that reproduced the problem, the command used to run the debugger, a backtrace, and a short explanation of the invalid state.

Breakpoints and watchpoints help when the crash happens later than the real bug. Inspecting a pointer before dereferencing it is often more useful than adding random print statements.
