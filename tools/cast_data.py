"""v1.6 cast: which vanilla portrait frames each generated sheet covers (shared by make_cast_kit.py
and build_cast_portraits.py).

SHEETS: sheet id -> (vanilla portrait dir, emotion, frame per panel, row-major; None = empty panel).
Frames not drawn in any sheet are filled by EXTRA (frame <- source frame), else 3 <- 1, else <- 0.
"""
STD = [0, 1, 2, 4, 5, 6]          # eyes open, half, closed, then three talk mouths
OSH = [0, 1, 2, 5, 6, 7]          # Oshiro's sets talk on 5-7 (3, 4 = blink end)
SHEETS = {
    # GPT-chan -> Granny (granny/: normal 15, laugh 4, mock 6, creepA 6, creepB 6)
    'gp_normal': ('granny', 'normal', STD),
    'gp_laugh': ('granny', 'laugh', [0, 1, 2, 3]),
    'gp_mock': ('granny', 'mock', [0, 1, 2, 3, 4, 5]),
    'gp_creepA': ('granny', 'creepA', [0, 4, 5, 6, 7, 8]),
    'gp_creepB': ('granny', 'creepB', [0, 4, 5, 6, 7, 8]),
    # Gemini-chan -> Oshiro (oshiro/: 74 frames)
    'gm_normal': ('oshiro', 'normal', OSH),
    'gm_normal_hands': ('oshiro', 'normal', [8, 9, 10, 11, 12, None]),
    'gm_worried': ('oshiro', 'worried', OSH),
    'gm_nervous': ('oshiro', 'nervous', [0, 1, 2, 4, 5, 7]),
    'gm_serious': ('oshiro', 'serious', OSH),
    'gm_sidehappy': ('oshiro', 'sidehappy', OSH),
    'gm_sidesuspicious': ('oshiro', 'sidesuspicious', OSH),
    'gm_sideworried': ('oshiro', 'sideworried', OSH),
    'gm_drama': ('oshiro', 'drama', [0, 1, 2, 3, 4, 5]),
    'gm_lostcontrol': ('oshiro', 'lostcontrol', [0, 1, 2, 3, 4, 5]),
    # the dad -> Mom on the phone (momph/: normal 7, concerned 7)
    'lw_normal': ('momph', 'normal', STD),
    'lw_concerned': ('momph', 'concerned', STD),
}
# vanilla frame numbers per dir/emotion (creepA/creepB skip 1-3, as in vanilla)
FRAMES = {
    'granny': dict(normal=range(15), laugh=range(4), mock=range(6),
                   creepA=[0, 4, 5, 6, 7, 8], creepB=[0, 4, 5, 6, 7, 8]),
    'oshiro': dict(normal=range(13), nervous=range(8), serious=range(8), worried=range(8), drama=range(6),
                   lostcontrol=range(6), sidehappy=range(8), sidesuspicious=range(8), sideworried=range(9)),
    'momph': dict(normal=range(7), concerned=range(7)),
    'exph': dict(normal=range(1)),
}
EXTRA = {
    ('granny', 'normal'): {7: 5, 8: 4, 9: 1, 10: 2, 11: 1, 12: 1, 13: 2, 14: 1},
    ('oshiro', 'nervous'): {3: 1, 6: 5},
    ('oshiro', 'sideworried'): {8: 0},
}
# character prefix -> (mod folder, vanilla portrait id, vanilla dir -> mod dir, reference sheet, background top/bottom)
CHARS = {
    'gp': ('GPTChan', 'portrait_granny', {'granny': 'GPTChan/granny'}, 'gp_normal',
           ((236, 232, 250), (176, 168, 214))),
    'gm': ('GeminiChan', 'portrait_oshiro', {'oshiro': 'GeminiChan/oshiro'}, 'gm_normal',
           ((214, 200, 255), (120, 96, 214))),
    'lw': ('LiangMom', 'portrait_mom_phone', {'momph': 'LiangMom/momph'}, 'lw_normal',
           ((196, 214, 246), (104, 128, 196))),
    'qw': ('QwenChan', 'portrait_ex_phone', {'exph': 'QwenChan/exph'}, None,
           ((40, 52, 96), (18, 24, 52))),
}
