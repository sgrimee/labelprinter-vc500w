#!/usr/bin/env python3
"""
CUPS queue worker for Brother VC-500W label printer

This worker processes jobs from the CUPS queue and sends them to the printer.
It handles printer busy states with retries and provides clear status updates.
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

# Try to import pycups, show helpful error if not installed
try:
    import cups  # type: ignore[import-not-found]
except ImportError:
    print("ERROR: pycups is not installed", file=sys.stderr)
    print("\nCUPS queue mode requires the pycups library.", file=sys.stderr)
    print("Install it with:", file=sys.stderr)
    print("  uv tool install --with pycups labelprinter", file=sys.stderr)
    print("  # or", file=sys.stderr)
    print("  pip install pycups", file=sys.stderr)
    sys.exit(1)

from labelprinter.print_text import load_config

# Seconds on top of the label-raw timeouts, for connecting and sending the image
TIMEOUT_MARGIN = 60


class QueueWorker:
    """Processes print jobs from CUPS queue"""

    def __init__(self, queue_name, dry_run=False, verbose=False):
        self.queue_name = queue_name
        self.dry_run = dry_run
        self.verbose = verbose
        self.conn = cups.Connection()
        self.config = load_config()

    def log(self, message, force=False):
        """Print log message if verbose or forced"""
        if self.verbose or force:
            print(message)

    def _extract_clean_error(self, error_output):
        """
        Extract a clean, user-friendly error message from subprocess output.

        Tries to extract just the error message without stack traces.
        Handles multi-line error messages (e.g., with "Possible solutions").
        Prioritizes ValueError and similar high-level errors over lower-level ones.

        Args:
            error_output: Raw stderr/stdout from subprocess

        Returns:
            Clean error message suitable for user display
        """
        if not error_output:
            return "Unknown error occurred"

        lines = error_output.split("\n")

        # Look for common error patterns, starting from the end (last error is usually most specific)
        error_patterns = [
            "ValueError:",
            "RuntimeError:",
            "OSError:",
            "ConnectionError:",
            "TimeoutError:",
            "IOError:",
            "socket.gaierror:",
            "Error:",
        ]

        # First pass: look for ValueError or other high-level errors
        for i in range(len(lines) - 1, -1, -1):
            line = lines[i]
            if any(line.strip().startswith(err) for err in error_patterns):
                # Found an error line, collect it and any following explanation lines
                error_lines = [line.strip()]

                # Collect following lines that are part of the error message
                # (indented lines or lines starting with "Possible solutions", bullet points, etc.)
                for next_line in lines[i + 1 :]:
                    next_stripped = next_line.strip()
                    # Stop if we hit a blank line or "Traceback"
                    if not next_stripped or next_stripped.startswith("Traceback"):
                        break
                    # Include continuation lines (bullet points, suggestions, etc.)
                    if next_stripped.startswith(
                        ("•", "-", "*", "Possible", "Try", "Check", "Update", "File")
                    ):
                        error_lines.append(next_stripped)
                    elif (
                        next_stripped
                        and not next_stripped[0].isupper()
                        and not next_stripped.startswith(("File", "Traceback"))
                    ):
                        # Include lowercase continuation lines
                        error_lines.append(next_stripped)
                    else:
                        break

                return "\n".join(error_lines)

        # Fallback: return last non-empty line if it looks like an error
        for line in reversed(lines):
            stripped = line.strip()
            if (
                stripped
                and not stripped.startswith("File")
                and "Traceback" not in stripped
            ):
                return stripped

        # Last resort: return first line if non-empty
        return lines[0].strip() if lines[0].strip() else "Unknown error occurred"

    def get_held_jobs(self):
        """Get all held/pending jobs from the queue"""
        try:
            jobs = self.conn.getJobs(
                which_jobs="not-completed",
                my_jobs=False,
                requested_attributes=[
                    "job-id",
                    "job-name",
                    "job-state",
                    "job-state-reasons",
                    "job-originating-user-name",
                    "job-printer-uri",
                    "document-name-supplied",
                ],
            )

            self.log(f"Found {len(jobs)} total not-completed jobs")

            # Filter to our queue and held jobs
            held_jobs = []
            for job_id, job_info in jobs.items():
                state = job_info.get("job-state")
                doc_name = job_info.get("document-name-supplied", "")
                self.log(f"  Job {job_id}: state={state}, document={doc_name}")

                # CUPS job state: 3 = pending (stopped printer), 4 = pending, 5 = held, 6 = processing
                if job_info.get("job-state") in [3, 4, 5]:  # pending or held
                    held_jobs.append((job_id, job_info))
                    self.log("    -> Added to processing list")

            self.log(f"Total jobs to process: {len(held_jobs)}")
            return sorted(held_jobs, key=lambda x: x[0])  # Sort by job ID

        except cups.IPPError as e:
            self.log(f"Error getting jobs from CUPS: {e}", force=True)
            return []

    def get_job_file(self, job_id, job_info):
        """
        Get the file path for a CUPS job

        Since we can't access /var/spool/cups without root,
        we use the document-name-supplied attribute which contains
        the original filename (basename only).
        """
        try:
            # document-name-supplied contains just the filename
            doc_name = job_info.get("document-name-supplied", "")

            if doc_name:
                # Try as absolute path first (if full path was provided)
                image_file = Path(doc_name)
                if image_file.is_absolute() and image_file.exists():
                    self.log(f"Found image file: {image_file}")
                    return image_file

                # Look in the dedicated labels directory
                labels_dir = (
                    Path.home() / ".local" / "share" / "labelprinter" / "images"
                )
                image_file = labels_dir / doc_name
                if image_file.exists():
                    self.log(f"Found image file: {image_file}")
                    return image_file

                self.log(f"Image file not found: {doc_name} (tried {labels_dir})")
            else:
                self.log("No document name in job info")

            return None

        except Exception as e:
            self.log(f"Error finding job file: {e}", force=True)
            return None

    def print_job(self, job_id, job_info):
        """
        Print a job using the existing label-raw infrastructure

        Returns:
            (success, error_message, should_retry)
        """
        job_name = job_info.get("job-name", f"Job {job_id}")

        self.log(f"\n{'=' * 60}", force=True)
        self.log(f"Processing job {job_id}: {job_name}", force=True)
        self.log(f"{'=' * 60}", force=True)

        # Get the job file
        job_file = self.get_job_file(job_id, job_info)
        if not job_file or not job_file.exists():
            error = "Job file not found (likely cleaned up or old job)"
            self.log(f"✗ {error}", force=True)
            self.log(f"  Auto-canceling stale job {job_id}", force=True)
            # Cancel the job since the file is missing
            try:
                self.conn.cancelJob(job_id, purge_job=True)
                self.log(f"  ✓ Job {job_id} canceled", force=True)
            except Exception as e:
                self.log(f"  Warning: Could not cancel job: {e}", force=True)
            # Return success=True to avoid "failed" tracking, but with special marker
            return (True, None, False)  # Treated as handled

        self.log(f"Job file: {job_file}")

        if self.dry_run:
            self.log(f"[DRY RUN] Would print: {job_file}", force=True)
            return (True, None, False)

        # label-raw may wait print_timeout for an idle printer, then again for
        # the print answer, so only a hung command should hit our own limit.
        print_timeout = int(self.config.get("print_timeout", 120))
        limit = 2 * print_timeout + TIMEOUT_MARGIN

        # Build label-raw command
        cmd = [
            "label-raw",
            "--host",
            self.config["host"],
            "--print-jpeg",
            str(job_file),
            "--timeout",
            str(print_timeout),
            "--direct",  # Force direct printing (avoid re-queuing to CUPS)
        ]

        # Note: label-raw doesn't have --debug flag
        # Verbose output is handled by capturing stderr

        # Execute label-raw
        try:
            if self.verbose:
                self.log(f"Executing: {' '.join(cmd)}")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=limit,
            )

            if result.returncode == 0:
                self.log(f"✓ Job {job_id} printed successfully", force=True)
                # Delete the image file to prevent CUPS respooling from processing it again
                try:
                    job_file.unlink()
                    self.log(
                        "  Deleted image file to prevent reprocessing", force=False
                    )
                except Exception as e:
                    self.log(
                        f"  Warning: Could not delete image file: {e}", force=False
                    )
                return (True, None, False)
            else:
                error_output = result.stderr.strip() or result.stdout.strip()

                # Check if error is due to printer being busy
                if (
                    "BUSY" in error_output.upper()
                    or "did not become idle" in error_output
                ):
                    self.log(
                        f"⏸  Printer is busy, job {job_id} will be retried", force=True
                    )
                    return (False, "Printer busy", True)  # Retry later

                # Extract clean error message (without stack trace)
                clean_error = self._extract_clean_error(error_output)

                # Log clean error message
                self.log(f"✗ Job {job_id} failed: {clean_error}", force=True)

                # In verbose mode, also show full output for debugging
                if self.verbose:
                    self.log("Full output for debugging:", force=True)
                    self.log(error_output, force=True)

                return (False, clean_error, False)  # Don't retry

        except subprocess.TimeoutExpired:
            error = (
                f"Print command timed out ({limit}s), the label may have been printed"
            )
            self.log(f"✗ Job {job_id} timed out", force=True)
            return (False, error, False)  # A retry could print it twice

        except Exception as e:
            error = f"Unexpected error: {str(e)}"
            self.log(f"✗ Job {job_id} error: {error}", force=True)
            return (False, error, False)  # Don't retry unexpected errors

    def mark_job_completed(self, job_id):
        """
        Mark a job as completed by canceling it from CUPS queue
        """
        try:
            self.conn.cancelJob(job_id, purge_job=True)
            self.log(f"  ✓ Job {job_id} removed from CUPS queue", force=False)
            return True
        except Exception as e:
            self.log(f"  Warning: Could not cancel job from CUPS: {e}", force=True)
            # Still return True since the print succeeded
            return True

    def mark_job_failed(self, job_id, error_message):
        """
        Mark a job as failed

        Leaves the job in the queue so user can investigate and retry manually.
        User can cancel with: label-queue cancel <job_id>
        """
        try:
            self.log(f"✗ Job {job_id} FAILED: {error_message}", force=True)
            self.log(
                f"  Job {job_id} remains in queue. To cancel: label-queue cancel {job_id}",
                force=True,
            )
            # Don't cancel - leave in queue for manual intervention
            return True
        except Exception as e:
            self.log(f"Warning: Error marking job {job_id} as failed: {e}", force=True)
            return False

    def process_queue(self, once=False, retry_delay=30, poll_interval=5):
        """
        Process all pending jobs in the queue

        By default, runs as a daemon (keeps running and waits for new jobs).
        Use --once to process current jobs and exit.

        Args:
            once: If True, exit after processing current batch (for cron jobs)
            retry_delay: Seconds to wait before retrying busy printer
            poll_interval: Seconds to wait before checking for new jobs
        """
        processed = 0
        failed = 0
        busy_jobs = []
        failed_jobs = []  # Track jobs that failed in this run (don't retry)

        if not once:
            self.log(
                "👀 Worker running in daemon mode - will keep running until stopped (Ctrl+C)",
                force=True,
            )
            self.log(f"   Polling every {poll_interval}s for new jobs", force=True)
        else:
            self.log(
                "Running in one-shot mode - will exit when current batch is done",
                force=True,
            )

        while True:
            jobs = self.get_held_jobs()

            # Check if all jobs are already failed in this run
            new_jobs = [job for job in jobs if job[0] not in failed_jobs]

            if not new_jobs:
                if busy_jobs:
                    # Have busy jobs to retry
                    self.log(
                        f"\nWaiting {retry_delay}s before retrying {len(busy_jobs)} busy job(s)...",
                        force=True,
                    )
                    time.sleep(retry_delay)
                    continue
                elif once:
                    # One-shot mode: exit when no more jobs
                    break
                else:
                    # Daemon mode: wait for new jobs
                    # (all current jobs have already failed or queue is empty)
                    if failed_jobs:
                        self.log(
                            f"All {len(failed_jobs)} job(s) failed. Waiting {poll_interval}s for new jobs...",
                            force=False,
                        )
                    else:
                        self.log(
                            f"Queue empty, waiting {poll_interval}s for new jobs...",
                            force=False,
                        )
                    time.sleep(poll_interval)
                    continue

            self.log(f"\nFound {len(new_jobs)} job(s) to process", force=True)

            for job_id, job_info in jobs:
                # Skip jobs we've already failed in this run
                if job_id in failed_jobs:
                    self.log(f"  Skipping job {job_id} (already failed in this run)")
                    continue

                # Process the job (no need to release since printer is disabled, not held)
                success, error, should_retry = self.print_job(job_id, job_info)

                if success:
                    self.mark_job_completed(job_id)
                    processed += 1
                elif should_retry:
                    busy_jobs.append(job_id)
                    self.log(
                        f"  Job {job_id} will be retried (printer busy)", force=True
                    )
                else:
                    self.mark_job_failed(job_id, error)
                    failed_jobs.append(job_id)  # Don't retry this job in this run
                    failed += 1

            # In one-shot mode, exit after processing once
            # In daemon mode, keep going
            if once:
                break

        # Summary (only shown when exiting, not in watch mode)
        self.log(f"\n{'=' * 60}", force=True)
        self.log("Queue processing complete", force=True)
        self.log(f"  Processed: {processed}", force=True)
        self.log(f"  Failed: {failed}", force=True)
        if busy_jobs:
            self.log(f"  Waiting (busy): {len(busy_jobs)}", force=True)
        if failed_jobs:
            self.log(f"  Remaining in queue (failed): {len(failed_jobs)}", force=True)
            self.log("  To cancel failed jobs: label-queue cancel <job-id>", force=True)
        self.log(f"{'=' * 60}", force=True)

        return processed, failed, len(busy_jobs)


def main():
    parser = argparse.ArgumentParser(
        description="Process print jobs from CUPS queue for Brother VC-500W"
    )
    parser.add_argument(
        "--queue-name", help="Name of CUPS queue (defaults to config value)"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Exit after processing current batch (for cron jobs). Default is to keep running as daemon.",
    )
    parser.add_argument(
        "--retry-delay",
        type=int,
        default=30,
        help="Seconds to wait before retrying busy jobs (default: 30)",
    )
    parser.add_argument(
        "--poll-interval",
        type=int,
        default=5,
        help="Seconds to wait before checking for new jobs in daemon mode (default: 5)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be printed without actually printing",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Show detailed output"
    )

    args = parser.parse_args()

    # Get config
    config = load_config()

    # Determine queue name
    if args.queue_name:
        queue_name = args.queue_name
    elif config.get("cups", {}).get("enabled"):
        queue_name = config["cups"].get("queue_name", "BrotherVC500W")
    else:
        print("ERROR: CUPS mode not enabled", file=sys.stderr)
        print("Run 'label-queue-setup' to configure CUPS queue", file=sys.stderr)
        sys.exit(1)

    if args.dry_run:
        print("[DRY RUN MODE - no actual printing will occur]")

    # Create worker and process queue
    worker = QueueWorker(queue_name, dry_run=args.dry_run, verbose=args.verbose)

    try:
        processed, failed, busy = worker.process_queue(
            once=args.once,
            retry_delay=args.retry_delay,
            poll_interval=args.poll_interval,
        )

        # Exit code indicates if there were failures
        if failed > 0:
            sys.exit(1)
        elif busy > 0 and args.once:
            sys.exit(2)  # Jobs waiting due to busy printer (only in --once mode)
        else:
            sys.exit(0)

    except KeyboardInterrupt:
        print("\n\n⏹  Worker stopped by user", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"\nERROR: {e}", file=sys.stderr)
        if args.verbose:
            import traceback

            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
