"""holder.py append|read <file> <line> <ready-flag> <seconds>

Opens <file> (append: writes <line> and flushes), creates <ready-flag>,
then keeps the handle open for <seconds>.
"""
import sys
import time

mode, path, line, flag, secs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
f = open(path, 'a' if mode == 'append' else 'r', encoding='utf-8', newline='\n')
if mode == 'append':
    f.write(line + '\n')
    f.flush()
open(flag, 'w').close()
time.sleep(secs)
f.close()
