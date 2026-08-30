#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build the built-in thread palettes (resources/palettes/*.json).

Sources:
  * DMC    : https://github.com/seanockert/rgb-to-dmc (rgb-dmc.json, 454 colors)
  * Anchor : Ink/Stitch project (https://github.com/inkstitch/inkstitch),
             palettes/InkStitch Anchor.gpl (~420 colors)
  * Gamma  : Gamma <-> DMC cross reference table (rukodelie72.ru),
             RGB taken from the equivalent DMC color.  Melange (P-xx) and
             metallic (M-xx) entries are included only where a DMC RGB
             equivalent exists.

Run from the repository root:  python scripts/build_palettes.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "mosaic_editor", "resources", "palettes")

DMC_JSON = "/tmp/rgb-to-dmc-master/rgb-dmc.json"
ANCHOR_GPL = "/tmp/inkstitch-main/palettes/InkStitch Anchor.gpl"

# ----------------------------------------------------------------------------
# Gamma <-> DMC cross reference (Gamma solid cotton).  Format "DMC:Gamma".
# Multiple rows may map to the same Gamma code; the first usable one wins.
# ----------------------------------------------------------------------------
GAMMA_MAP = """
blanc:0415 Ecru:0001 150:3235 151:3236 152:3013 153:3251 154:0909 154:3237
155:3238 156:3048 157:3239 158:3240 159:3049 159:3241 160:3050 161:3242
162:3243 163:0956 163:3063 164:3252 165:3244 166:0818 166:3245 167:3253
168:3045 169:3046 208:0111 209:3107 210:0076 211:1095 221:0865 221:3097
223:3014 224:0875 224:3095 225:0765 300:0002 300:0219 300:0930 301:3022
304:4055 307:3192 309:3090 310:0420 311:3119 312:3118 315:3099 316:3098
317:3232 317:3258 318:0004 318:3256 319:0719 320:3151 321:0120 322:3052
326:0064 327:3108 333:0079 334:0757 335:3089 336:0026 340:0078 341:3047
347:0062 349:0708 350:0707 351:0705 351:0314 352:3073 353:0703 355:3211
356:0768 367:0089 368:0716 369:0715 370:3068 371:3175 372:0092 400:3023
402:3207 407:3031 413:3233 413:3259 414:0061 414:3257 415:0006 415:0966
415:3255 420:3184 433:0217 433:0809 433:0929 434:0022 435:0007 436:3218
437:0054 444:0516 445:0041 445:0514 445:5140 451:0674 452:0053 452:0067
452:0672 453:0670 469:0090 470:3161 471:0008 472:0816 498:0709 500:0960
501:0957 502:3145 503:0954 504:0953 505:3246 517:0513 518:3055 519:3054
520:3167 522:3065 523:3166 524:3165 535:3230 543:3033 550:0075 552:0077
553:0074 554:0727 561:0958 561:3142 562:3141 563:3140 564:4105 580:3170
580:0820 581:3169 597:3056 598:3130 598:0854 600:3105 601:3104 602:0071
602:0404 603:0204 604:0070 604:0202 605:0114 606:0011 608:0315 610:3181
611:0917 612:3180 613:3179 632:3216 640:3037 642:0059 644:3247 645:0154
645:3229 646:0060 647:0152 648:0150 648:3044 666:0012 666:0119 676:2125
677:0096 680:3188 699:3158 700:0014 701:0321 702:0210 702:0319 703:3157
703:0209 704:0207 712:3036 718:0073 720:0109 721:0108 722:3204 725:3194
726:3193 727:0016 728:3248 729:3019 730:3173 731:3172 732:3171 733:0010
734:0017 734:0653 738:0098 738:0803 739:0018 739:0802 740:3196 741:0105
741:3195 742:0019 743:0104 744:0020 745:0021 746:3187 747:0852 754:3025
758:0051 760:3012 761:3011 762:3231 772:0500 775:0753 776:3087 777:0406
778:0876 779:3249 780:0216 780:3186 781:0215 781:2135 782:3185 783:0097
783:0214 791:0308 792:0080 793:3111 794:0023 794:0756 796:0083 797:0306
798:0082 799:0005 799:3113 800:0027 801:0055 801:0657 806:3128 807:3127
809:0304 813:3116 814:0407 814:0409 815:0867 816:0869 817:0024 818:0902
819:0025 820:3114 822:3225 824:0003 824:5135 825:0084 826:0512 827:3115
828:3053 829:3178 830:3177 830:0655 831:0094 832:0654 833:3176 834:3069
838:0811 839:3222 840:3221 841:0057 842:3220 844:0154 869:3183 890:3152
891:0118 892:3078 893:0116 894:3077 895:0720 898:0220 899:3088 900:3201
902:0028 902:0410 902:0870 904:0029 905:0030 906:3160 907:3159 909:0013
910:0088 911:0015 912:0504 913:3148 915:3106 917:0031 918:0771 919:3206
920:0032 921:3205 922:0046 924:0666 926:0664 926:3146 927:0662 927:0663
928:0661 930:0971 931:0970 932:0755 934:0155 934:3164 935:3163 936:3162
937:0821 938:0812 939:3120 943:3135 945:0924 946:0044 947:3200 948:0309
948:3024 950:3030 951:3021 954:0502 955:3147 956:3080 957:3079 958:0606
959:0605 961:3083 962:3082 963:0201 964:3132 966:3150 966:4105 967:0310
970:3199 971:3198 972:3197 973:0042 973:5165 975:0928 976:0049 977:3210
986:3154 987:0718 988:0717 988:3153 989:0033 991:3139 991:0506 992:3060
993:3137 995:0086 996:3121 3011:3174 3012:3067 3013:3066 3021:3228
3022:3040 3023:3039 3024:3038 3031:3224 3032:3226 3033:0009 3041:3017
3042:0417 3045:3018 3046:0093 3047:0095 3051:0035 3052:3064 3053:0091
3064:0925 3072:3043 3078:0101 3078:0102 3325:3051 3326:0066 3328:3072
3340:3202 3341:0312 3345:3156 3346:3155 3347:0614 3348:6115 3354:0904
3354:3091 3362:0823 3363:0036 3364:3168 3371:3219 3607:0072 3608:0609
3609:0037 3609:6080 3685:0038 3687:0906 3688:0905 3689:3093 3705:3076
3706:3075 3708:3074 3712:3071 3713:3010 3716:3081 3721:3096 3722:3015
3726:0879 3727:3016 3731:3092 3733:0065 3740:3101 3743:0725 3743:0416
3746:3110 3747:3109 3750:0972 3752:0754 3753:0967 3755:3117 3756:0752
3760:3125 3761:3124 3765:3129 3766:0855 3768:0039 3768:0665 3770:0040
3771:3026 3772:3215 3773:0052 3774:3214 3776:0048 3777:3212 3778:0767
3779:3213 3781:3223 3782:0915 3782:3041 3787:3227 3790:0058 3790:0919
3799:3070 3799:3260 3801:0063 3802:3100 3803:3094 3803:0907 3804:3103
3805:0069 3806:0402 3807:0759 3808:0860 3809:0857 3810:0856 3810:3057
3811:0853 3811:6035 3812:3133 3812:6075 3813:3144 3814:3138 3815:0411
3815:3143 3816:3062 3817:3061 3818:3149 3818:0414 3819:0817 3820:3020
3821:3190 3822:0099 3823:0043 3824:0045 3825:3203 3826:0926 3827:0050
3828:3182 3829:3189 3830:3027 3831:3086 3832:3085 3833:3084 3834:3102
3835:0730 3836:0068 3837:0112 3838:3112 3839:0081 3840:0302 3841:0301
3842:3126 3843:3122 3844:0085 3845:0087 3846:3123 3847:3131 3848:3059
3849:3058 3850:3136 3851:3134 3852:3191 3853:0107 3854:3209 3855:3208
3856:0047 3857:0772 3858:3029 3859:3028 3860:3032 3861:3217 3862:0808
3863:3035 3864:3034 3864:0056 3865:3250 3866:0034 3866:3042
# Gamma-only entries (no direct DMC) mapped through Anchor equivalents
0213:0213a 0316:0316a 0419:0419a 0611:0611a 0613:0613a 0616:0616a
0644:0644a 0652:0652a 0673:0673a 0676:0676a 0758:0758a 0804:0804a
0805:0805a 0806:0806a 0807:0807a 0815:0815a 0871:0871a 0877:0877a
0927:0927a 0969:0969a 2130:2130a 4195:4195a 5130:5130a 0206:0206a
0212:0212a 0501:0501a 0729:0729a 0858:0858a 0859:0859a
"""

# Anchor-number based fallbacks for the Gamma-only codes above
# (Gamma code -> Anchor code), taken from the same cross reference table.
GAMMA_ONLY_ANCHOR = {
    "0316": "241", "0419": "872", "0611": "78", "0613": "265",
    "0616": "1044", "0644": "392", "0652": "278", "0673": "232",
    "0676": "273", "0758": "1035", "0804": "373", "0805": "374",
    "0806": "374", "0807": "375", "0815": "802", "0871": "72",
    "0877": "1017", "0927": "355", "0969": "235", "2130": "362",
    "4195": "873", "5130": "292", "0213": "246", "0206": None,
    "0212": None, "0501": None, "0729": None, "0858": None, "0859": None,
}


def build_dmc():
    with open(DMC_JSON, encoding="utf-8") as f:
        raw = json.load(f)
    out = []
    for e in raw:
        code = str(e["floss"]).strip()
        out.append({
            "code": "DMC-" + code,
            "name": e["description"].strip(),
            "r": int(e["r"]), "g": int(e["g"]), "b": int(e["b"]),
        })
    # Special DMC codes missing from the source dataset
    extra = [
        {"code": "DMC-B5200", "name": "Snow White", "r": 255, "g": 255, "b": 252},
        {"code": "DMC-blanc", "name": "White", "r": 252, "g": 250, "b": 244},
        {"code": "DMC-Ecru", "name": "Ecru", "r": 236, "g": 229, "b": 208},
    ]
    have = {e["code"] for e in out}
    for e in extra:
        if e["code"] not in have:
            out.append(e)
    return out


def build_anchor():
    out = []
    with open(ANCHOR_GPL, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith(("GIMP", "Name:", "Columns:", "#")):
                continue
            m = re.match(r"^(\d+)\s+(\d+)\s+(\d+)\s+(.+?)\s+(\S+)$", line)
            if not m:
                continue
            r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
            name = m.group(4).strip()
            num = m.group(5).strip()
            out.append({"code": "Anchor-" + num, "name": name,
                        "r": r, "g": g, "b": b})
    # de-duplicate by code (first wins)
    seen, uniq = set(), []
    for e in out:
        if e["code"] in seen:
            continue
        seen.add(e["code"])
        uniq.append(e)
    return uniq


def build_gamma(dmc_entries, anchor_entries):
    dmc_by_suffix = {}
    for e in dmc_entries:
        dmc_by_suffix[e["code"][4:].lower()] = e
    anchor_by_suffix = {}
    for e in anchor_entries:
        anchor_by_suffix[e["code"][7:]] = e

    out = []
    seen = set()
    tokens = []
    for line in GAMMA_MAP.splitlines():
        line = line.split("#", 1)[0]
        tokens.extend(line.split())
    for pair in tokens:
        pair = pair.strip()
        if not pair or pair.startswith("#"):
            continue
        dmc_code, gamma_code = pair.split(":")
        base = dmc_code.lower()
        note = ""
        src = dmc_by_suffix.get(base)
        if src is None and gamma_code.endswith("a"):
            gc = gamma_code[:-1]
            anc = GAMMA_ONLY_ANCHOR.get(gc)
            if anc and anc in anchor_by_suffix:
                src = anchor_by_suffix[anc]
                note = "(≈Anchor %s)" % anc
        if src is None:
            continue
        gc = gamma_code[:-1] if gamma_code.endswith("a") else gamma_code
        if gc in seen:
            continue
        seen.add(gc)
        name = "%s %s" % (src["name"], note or "(≈%s)" % src["code"])
        out.append({"code": "Gamma-" + gc, "name": name.strip(),
                    "r": src["r"], "g": src["g"], "b": src["b"]})
    return out


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    dmc = build_dmc()
    anchor = build_anchor()
    gamma = build_gamma(dmc, anchor)
    for fname, data in (("dmc.json", dmc), ("anchor.json", anchor),
                        ("gamma.json", gamma)):
        path = os.path.join(OUT_DIR, fname)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print("%-12s %4d colors" % (fname, len(data)))


if __name__ == "__main__":
    sys.exit(main())
