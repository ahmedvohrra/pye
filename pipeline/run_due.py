"""Send approved replies whose send_after time has passed. Run by Windows.

Windows task "Pye send due replies" runs this every 15 minutes with
pythonw.exe (no console window, which Task Scheduler was killing with
0xC000013A). It needs no Claude session, so a closed app or a Claude usage
limit cannot stop a send: on 2 Dec a scheduled Claude run hit the 5-hour
limit and the Mr Gyro's reply never went out.

send_followups.py still enforces everything: the lead's 8-17 weekday window,
one send per key, never a cancelled entry, retry without double sends.
Output goes to build/due-runner.log.
"""
import contextlib
import datetime
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
LOG = os.path.join(ROOT, 'build', 'due-runner.log')
os.chdir(ROOT)
sys.path.insert(0, HERE)

with io.open(LOG, 'a', encoding='utf-8') as f, contextlib.redirect_stdout(f), contextlib.redirect_stderr(f):
    print('==== %s UTC' % datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M'))
    try:
        import send_followups
        sys.argv = ['send_followups.py', '--due']
        send_followups.main()
    except SystemExit:
        pass
    except Exception as e:                       # keep the error in the log
        import traceback
        traceback.print_exc()
        print('RUNNER ERROR: %s' % e)
