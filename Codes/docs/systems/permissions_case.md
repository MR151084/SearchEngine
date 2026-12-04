# Permission Case Study

A program attempted to write a report into `/var/log/course-output.txt` and failed with permission denied. Running everything with root privileges hides the problem but does not explain it. The safer fix is to write into a project output directory owned by the current user.

The important lesson is not the exact path. The lesson is that file ownership, directory permissions, and process identity affect reproducibility. A clean command line tool should fail with a useful error message when the output directory is not writable.
