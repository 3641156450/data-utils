# -*- coding: utf-8 -*-
r"""xxx \uXXXX xxcompanyxxxxxxxxxxx。

xxxxxxxxxxxxxxx \\uXXXX xx，xxxxxxxxxxxxxxx。
xxxxxxxxxxx：listed/xx/xx/xxxxxxxxxx，xxxxxxxxxxxx。
"""
import re

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')


def decode_name(s):
    """xxx \\uXXXX xxxxxxxxx；xxxxxxxxxxx。"""
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')


#
BAD_DECODED = {
    'xxx',                       # xxxxxx
    'xxx', 'xx', 'xx', 'xxx', 'xx', 'xx',  # listed/xxxx
    'xxxx', 'xxx',           # xxx
    'xxx',                       # xxxx
    'xxx',                       # listedxx
    'xx', 'xx', 'xxxx', 'xxx', 'châteraisé',
    'xxxx',                     # xxxx/xxmedia
    'prince jewellery xxxx',   # xxxx
    'tendon tenya xx',            # xxxxxx
    'xxxx',                     # xxxxxx
    'primada xxx',               # xxxx
    'xxx',                       # xxxx
}
