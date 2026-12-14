import os
for k in sorted(os.environ):
    if k.upper().startswith('XS_'):
        print('DIFF::' + k[3:].lower() + '=' + os.environ[k])
