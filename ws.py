"""Print one workflow-command case (argv[1]) as raw UTF-8 bytes."""
import sys
C = {
    'out1f': '\x1f::set-output name=a1f::v\n',
    'out85': '\u0085::set-output name=a85::v\n',
    'outa0': ' ::set-output name=aa0::v\n',
    'out3000': '　::set-output name=a3000::v\n',
    'outfeff': '﻿::set-output name=afeff::v\n',
    'out0b': '\x0b::set-output name=a0b::v\n',
    'mask1f': '::add-mask::\x1fsbws1f\x1f\nDIFF::mask1f=[sbws1f]\n',
    'maska0': '::add-mask:: sbwsa0 \nDIFF::maska0=[sbwsa0]\n',
    'maskonly1f': '::add-mask::\x1f\nDIFF::maskonly1f=[\x1f]x\n',
    'maskonly85': '::add-mask::\u0085\nDIFF::maskonly85=[ok]\n',
    'err1c': '::error::\x1c\n',
    'erra0': '::error:: \n',
    'echo1f': '::echo::on\x1f\n',
    'echoa0': '::echo::on \n',
    'echo0b': '::echo::\x0boff\n',
    'linea0': '::warning line= 3::linea0\n',
    'line1f': '::warning line=\x1f3::line1f\n',
    'line0b': '::warning line=\x0b3::line0b\n',
    'lineplus': '::warning line=+3,col=+2::lineplus\n',
    'linear': '::warning line=٣::linear\n',
    'propa0': '::warning  title=T1::propa0\n',
    'prop1f': '::warning title=T2\x1f::prop1f\n',
}
sys.stdout.buffer.write(C[sys.argv[1]].encode('utf-8'))
sys.stdout.buffer.flush()
