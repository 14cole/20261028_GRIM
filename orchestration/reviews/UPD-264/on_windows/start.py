"""What the other files in this folder have in common: they start the checks of this review on a runner that gives them only the checkout."""
import os, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__))


def run(*jobs, at_once=2):
    """Each job is the script's name and its arguments behind the checkout."""
    tree, waiting, running, failed = os.path.abspath(sys.argv[1]), list(jobs), [], 0
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
    while waiting or running:
        while waiting and len(running) < at_once:
            script, *more = waiting.pop(0)
            running.append(subprocess.Popen([sys.executable, '-W', 'ignore', os.path.join(here, '..', script), tree, *more], env=env))
        time.sleep(1)
        for job in [job for job in running if job.poll() is not None]:
            running.remove(job)
            failed += job.returncode != 0
    print('=== all ended,', failed, 'with an error')
    sys.exit(1 if failed else 0)
