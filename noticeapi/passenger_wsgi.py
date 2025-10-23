import sys
import os

# Add your project directory to the Python path
sys.path.insert(0, os.path.dirname(__file__))

# Set environment variable for Django settings module
os.environ['DJANGO_SETTINGS_MODULE'] = 'noticeboard_api.settings'

# Activate virtualenv
activate_env = os.path.expanduser('~/virtualenv/public_html/noticeapi/3.12/bin/activate_this.py')
with open(activate_env) as f:
    exec(f.read(), {'__file__': activate_env})

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
