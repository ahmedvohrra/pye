"""Email a report to Ahmed, and only to Ahmed.

  python pipeline/mail_ahmed.py "<subject>" build/reports/<file>.html

Sends through Gmail SMTP with an app password. Needs in .env:
  GMAIL_USER          the Gmail address that sends (Ahmed's own)
  GMAIL_APP_PASSWORD  a Google app password for that address

The recipient is fixed below and cannot be passed in, so nothing that calls
this can ever reach Jegil, a client or a lead.
"""
import os
import smtplib
import sys
from email.mime.text import MIMEText

HERE = os.path.dirname(os.path.abspath(__file__))
TO = 'ahmed.vohra@mypyepos.com'  # Ahmed, 2026-12-02: all reports here


def env(name):
    for path in (os.path.join(HERE, '..', '.env'), os.path.expanduser('~/.env')):
        if os.path.exists(path):
            for line in open(path, encoding='utf-8'):
                if line.startswith(name + '='):
                    return line.split('=', 1)[1].strip().strip('"')
    raise SystemExit('%s missing from .env' % name)


def send(subject, html_path):
    user, pw = env('GMAIL_USER'), env('GMAIL_APP_PASSWORD')
    msg = MIMEText(open(html_path, encoding='utf-8').read(), 'html', 'utf-8')
    msg['Subject'], msg['From'], msg['To'] = subject, user, TO
    with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=60) as s:
        s.login(user, pw.replace(' ', ''))
        s.sendmail(user, [TO], msg.as_string())
    print('sent to', TO)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    send(sys.argv[1], sys.argv[2])
