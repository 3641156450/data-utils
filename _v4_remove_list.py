# -*- coding: utf-8 -*-
"""xxxxxxxxx：xxxxxxxxxcompanyxxxxxx。

xcompanyxxx（xxxxxxx），xxxx——xxxxxxxxxxx。
xx (xxx, xx)。xxxxxxxxx，xxxxxxxx。
"""
from _human2_bad_names import norm

V4_REMOVE = [
#
    ('f45 training', 'xxxx'), ('fit24', 'xxxx'),
    ('sdm jazz', 'xxcollege'), ('raw personal training', 'xxxx'),
    ('one personal training', 'xxxx'), ('goji studios', 'xxxx'),
    ('bodyexpress', 'xx'), ('xxxxxx', 'xxxx'),
    ('xxxxx', 'xxxx'), ("master kim's mei foo martial arts", 'xx'),
    ('yogis lab', 'xx'), ('power boxing', 'xx'),
    ('letsfitmicky', 'TRXxx'), ('xxxxx', 'xxx'),
    ('golfzon', 'xxxxx'), ('xxxxxxx', 'xxtraining'),
    ('base performance', 'xxxxxx'), ("let's spin studio", 'xxxx'),
    ('tula movement', 'xxtraining'), ('howan ballet', 'xxx'),
    ('spinderella pole', 'xxx'), ('leading archery', 'xx'),
    ('pickleball', 'xxxxxx'), ('xxx dojo', 'xx'),
    ('16fit', 'xx'), ('xo pole', 'xxx'), ('poleup', 'xxx'),
    ('xxxx', 'xxtraining'), ('wing chun tong', 'xxxx'),
    ('the vocalist studio', 'xxtraining'), ('xxxxxx', 'xxxx'),
    ('msj taekwondo', 'xxx'), ('xx', 'xx'),
    ('nrg taekwondo', 'xxx'), ('xxxxxxx', 'xxxx'),
    ('training for life', 'xxxx'), ('xxxx', 'xxxx'),
    ('lalafit studio', 'xx'), ('star dancing club', 'xxxx'),
    ('dojo studio', 'xx'), ('espada bjj', 'xxxx'),
    ('moove - the motion hub', 'xxxx'), ('xxx', 'xx'),
    ('sapere aude study room', 'xxx'), ('m48 wellness lab', 'xxxx'),
#
    ('xxxxxxxx', 'governmentxxxx'), ('xxxxxxxxxx', 'xxxxxx'),
    ('promenade wifi hotspot', 'governmentWiFixx'), ('central harbourfront event space', 'governmentxxxx'),
    ('the regionxxxxxxxxx', 'xxxx'), ('xxx', 'xxx'),
    ('xxx', 'xxx'), ('po on road market', 'governmentxx'),
    ('chui yu road rest garden', 'xxx'), ('li cheng uk garden', 'xx'),
    ('sham shui po market', 'governmentxx'), ('tai po sports ground', 'xxx'),
    ('kwong fuk football ground', 'xxx'), ('xxxx', 'xxx'),
    ('xxx', 'xx'), ('xxx', 'xx'), ('chui lok street garden', 'xxx'),
    ('tai po farmers', 'xxxx'), ('xxxxxx', 'xxxxx'),
    ('xxxx', 'xx'), ('plover cove road market', 'governmentxx'),
    ('xxxx', 'xx'), ('xxxxx', 'xxx'), ('xxxx', 'listed/xenterprise'),
#
    ('a.c.j international recruitment', 'xxxx'),
    ('esquel graduate recruitment', 'xxxx'), ('r.e.d recruitment', 'xxxx'),
#
    ('xxxx', 'xx/finance'), ('wave chow', 'insurancexxMDRT'),
    ('german life global', 'insurance/finance'), ('xxxx', 'insurance/finance'),
#
    ('china 3d digital entertainment', 'mediaxx'), ('themediaprohk', 'media'),
    ('mcl cheung sha wan', 'xx'), ('xxxxxx', 'xxxx'),
    ('xxxxxxx', 'xxx'), ('on board boardgame', 'xxx'),
    ('q xxxxx', 'xxx'), ('pot black snooker', 'xxx'),
    ('luckydarts', 'xxxx'),
#
    ('geneharbor', 'xxx'), ('xxxx', 'xxx'),
    ('xxx', 'xxx'), ('xxxxx', 'xxxx'),
    ('sante young organic', 'xxx'), ('xxxxxxx', 'xxmedical'),
#
    ('videotage', 'xxxxxx'), ('xxxxxxx', 'xthe regionenterprisexx'),
]

#
V4_KEEP = [
    'xxxxx',       # xxxx
    'xxxxxx',     # xxxx
    'xxxx', 'xxxx',  # xxxxx
    'xxxxxx',     # xxxxxx
    'grace pearl',      # xxmfg
    'dr. car servicing',  # xxxx
    'dr. so restaurant',  # xxxx
    'inversion fitness equipment',  # xxxxxxx
    'xxxxxxx',   # xxxxxxx
    'xxx', 'xxx',  # xxxx/xxxxxx，xxxx
    'xxxxxx',     # xxxxx，xxxxxx「xxx」xx
]

def hit_reason(name):
    n = norm(name)
    if any(norm(k) in n for k in V4_KEEP):
        return None
    for k, why in V4_REMOVE:
        if norm(k) in n:
            return why
    return None
