"""Smallest check that scrubbing removes outlet cues and keeps ordinary words. Run: python test_build_sample.py"""
import collections
import build_sample as b

pats = b.build_patterns(set(b.EXTRA_UNAMBIG) | {"وكالة وفا"}, {"wafa.ps", "aljazeera.net"}, {"Tarek Amara"})


def s(t):
    return b.scrub(t, pats, collections.Counter(), [])


assert "رويترز" not in s("قال مسؤول لوكالة رويترز إن القصف استمر طوال الليل في غزة.")
assert "لوكالة الأنباء الفرنسية" not in s("وقال المحلل لوكالة الأنباء الفرنسية إن الوضع صعب جدا.")
assert "معا" not in s("رام الله- معا- قالت وزارة الصحة إن عدد الضحايا ارتفع.")
assert "الجزيرة" not in s("وأضاف في تصريح لقناة (الجزيرة) أن القوات دخلت.")
assert "Reporting" not in s("Text here.\nReporting by Tarek Amara in Tunis; Editing by Someone Else and Another Person")
assert "pic.twitter" not in s("صورة pic.twitter.com/abc123 من الرباط")
assert "@qudsn" not in s("كما نشرت @qudsn صورا")
kept = s("الشرق الأوسط يشهد توترا، وكان القدس هادئا في الأيام الماضية معا.")
assert all(w in kept for w in ["الشرق الأوسط", "وكان", "القدس", "الأيام", "معا"]), kept
c = collections.Counter()
r = b.residual_cues("اغتيال مراسل [المصدر] محمد أبو حطب، جريمة\nقناة [المصدر] October 7, 2023\nمراسل #[المصدر] أحمد غانم #فلسطين\nوقال مراسل [المصدر] في غزة إن\nText.\nAre you relying on [المصدر] for coverage?\nJoin.", c)
assert "أبو حطب" not in r and "October" not in r and "غانم" not in r and "relying" not in r, r
assert "مراسل [المصدر] في غزة" in r and "اغتيال مراسل [المصدر]، جريمة" in r, r
print("ok")
