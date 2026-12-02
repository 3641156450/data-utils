# -*- coding: utf-8 -*-
"""xxxxxxxxxxx：xxxxxxcompanyx（xxxxxxxxx）。"""
from _human2_bad_names import norm

#
ADDED_BAD = [
    'xxxxx macpherson stadium',      # xxxx/xxxx
    'top bowl tenpin bowling',             # xxxx
    'xxxxxsourcexx fung tsz employment resource centre',  # xxxxxx
    'ma por properties agency',            # realestatexx
    'xxxxxxxxxxxxxxx li dak sum yip yio chin kenneth li conference lodge',  # xxxxxx
    'kehong biology (rg) co., limited',    # xxxmed
    'dr. lai chi lun',                     # doctorclinic
    'airwallex',                           # xxxx/finance
    'hong kong aerospace satellite tracking and control limited',  # government/xxxx
    'sheraton valuers ltd',                # xx/realestatefinance
    'xxx caltex',                       # xxxxxx
    'xxltdcompany',                        # religionxxxx，xxx
    'xxx tai wo tang',                  # xxxxx，xxx
]
_BAD_SET = {norm(x) for x in ADDED_BAD}

def is_added_bad(name):
    return norm(name) in _BAD_SET
