#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AstroDice Engine: Cryptographic True-Random Roller & Whole-Sign Flight/Dignity Calculator.
Zero external dependencies (Python 3 standard library only).

Usage:
  1. Roll dice (single or multiple for A/B choices) + auto-analyze:
     python astro_dice_engine.py roll
     python astro_dice_engine.py roll --count 2 --labels "方案A：留原公司" "方案B：去新offer"

  2. Analyze a specific rolled combination:
     python astro_dice_engine.py analyze 金星 天蝎 7
     python astro_dice_engine.py analyze "火星 处女 5宫"
     python astro_dice_engine.py analyze 北交点 双子座 第3宫
"""

import argparse
import json
import secrets
import sys
from typing import Dict, List, Optional, Tuple

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

PLANETS = [
    ("太阳", "☉", "Sun"),
    ("月亮", "☽", "Moon"),
    ("水星", "☿", "Mercury"),
    ("金星", "♀", "Venus"),
    ("火星", "♂", "Mars"),
    ("木星", "♃", "Jupiter"),
    ("土星", "♄", "Saturn"),
    ("天王星", "♅", "Uranus"),
    ("海王星", "♆", "Neptune"),
    ("冥王星", "♇", "Pluto"),
    ("北交点", "☊", "North Node"),
    ("南交点", "☋", "South Node"),
]

SIGNS = [
    ("白羊座", "♈", "Aries", "火象 (Fire)", "开创 (Cardinal)"),
    ("金牛座", "♉", "Taurus", "土象 (Earth)", "固定 (Fixed)"),
    ("双子座", "♊", "Gemini", "风象 (Air)", "变动 (Mutable)"),
    ("巨蟹座", "♋", "Cancer", "水象 (Water)", "开创 (Cardinal)"),
    ("狮子座", "♌", "Leo", "火象 (Fire)", "固定 (Fixed)"),
    ("处女座", "♍", "Virgo", "土象 (Earth)", "变动 (Mutable)"),
    ("天秤座", "♎", "Libra", "风象 (Air)", "开创 (Cardinal)"),
    ("天蝎座", "♏", "Scorpio", "水象 (Water)", "固定 (Fixed)"),
    ("射手座", "♐", "Sagittarius", "火象 (Fire)", "变动 (Mutable)"),
    ("摩羯座", "♑", "Capricorn", "土象 (Earth)", "开创 (Cardinal)"),
    ("水瓶座", "♒", "Aquarius", "风象 (Air)", "固定 (Fixed)"),
    ("双鱼座", "♓", "Pisces", "水象 (Water)", "变动 (Mutable)"),
]

HOUSE_TOPICS = {
    1: "自我状态、外在姿态、主动权、身体与当下第一反应",
    2: "正财收入、个人资产、自我价值感、安全感与占有物",
    3: "日常沟通、短途出行、文书签约、学习考试、兄弟姐妹与邻里",
    4: "家庭原生、房屋居所、内心安全感底色、父亲/长辈、事情的根基与结局",
    5: "恋爱暧昧、娱乐创作、才华展示、子女宠物、投机偏财与纯粹快乐",
    6: "日常琐事、职场执行、下属同事、身心健康、服务劳碌与细节磨合",
    7: "一对一关系、伴侣婚姻、明确合作方、公开竞争对手、契约谈判",
    8: "深层绑定、共同财产/偏财借贷、亲密欲望、危机转化、心理执念与秘密",
    9: "高等教育、远行出国、法律出版、长远愿景、三观信仰与贵人指引",
    10: "事业成就、社会名望、上司权威、公开形象、母亲/长辈与目标结果",
    11: "朋友社群、人脉资源、团队协作、粉丝受众、公司平台福利与未来愿景",
    12: "潜意识、隐秘心事、幕后酝酿、逃避退缩、业力因果、睡眠与盲区消耗",
}

# Classical Essential Dignities (Ptolemaic / Traditional 7 Planets)
CLASSICAL_DIGNITIES = {
    "太阳": {"domicile": ["狮子座"], "exaltation": ["白羊座"], "detriment": ["水瓶座"], "fall": ["天秤座"]},
    "月亮": {"domicile": ["巨蟹座"], "exaltation": ["金牛座"], "detriment": ["摩羯座"], "fall": ["天蝎座"]},
    "水星": {"domicile": ["双子座", "处女座"], "exaltation": ["处女座"], "detriment": ["射手座", "双鱼座"], "fall": ["双鱼座"]},
    "金星": {"domicile": ["金牛座", "天秤座"], "exaltation": ["双鱼座"], "detriment": ["天蝎座", "白羊座"], "fall": ["处女座"]},
    "火星": {"domicile": ["白羊座", "天蝎座"], "exaltation": ["摩羯座"], "detriment": ["天秤座", "金牛座"], "fall": ["巨蟹座"]},
    "木星": {"domicile": ["射手座", "双鱼座"], "exaltation": ["巨蟹座"], "detriment": ["双子座", "处女座"], "fall": ["摩羯座"]},
    "土星": {"domicile": ["摩羯座", "水瓶座"], "exaltation": ["天秤座"], "detriment": ["巨蟹座", "狮子座"], "fall": ["白羊座"]},
}

# Modern Co-rulerships for Outer Planets
MODERN_RULERSHIPS = {
    "天王星": {"domicile": ["水瓶座"], "detriment": ["狮子座"], "note": "三王星不套用严格古典耀升/落陷（现代部分流派视天王天蝎耀升/金牛落陷，仅作次要参考），重点看水瓶/狮子轴线的突变与抽离特质。"},
    "海王星": {"domicile": ["双鱼座"], "detriment": ["处女座"], "note": "现代守护双鱼、失势于处女；重点看消融边界、理想滤镜、直觉或迷雾感。"},
    "冥王星": {"domicile": ["天蝎座"], "detriment": ["金牛座"], "note": "现代守护天蝎、失势于金牛；重点看极端执念、权力博弈、彻底重构或深层恐惧。"},
}

# Traditional Planetary Joys (Hellenistic Accidental Dignity)
PLANETARY_JOYS = {
    "水星": 1,
    "月亮": 3,
    "金星": 5,
    "火星": 6,
    "太阳": 9,
    "木星": 11,
    "土星": 12,
}

PLANET_ALIASES = {
    "日": "太阳", "太阳": "太阳", "sun": "太阳",
    "月": "月亮", "月亮": "月亮", "moon": "月亮",
    "水": "水星", "水星": "水星", "mercury": "水星",
    "金": "金星", "金星": "金星", "venus": "金星",
    "火": "火星", "火星": "火星", "mars": "火星",
    "木": "木星", "木星": "木星", "jupiter": "木星",
    "土": "土星", "土星": "土星", "saturn": "土星",
    "天": "天王星", "天王": "天王星", "天王星": "天王星", "uranus": "天王星",
    "海": "海王星", "海王": "海王星", "海王星": "海王星", "neptune": "海王星",
    "冥": "冥王星", "冥王": "冥王星", "冥王星": "冥王星", "pluto": "冥王星",
    "北交": "北交点", "北交点": "北交点", "龙头": "北交点", "northnode": "北交点", "nn": "北交点",
    "南交": "南交点", "南交点": "南交点", "龙尾": "南交点", "southnode": "南交点", "sn": "南交点",
}

SIGN_ALIASES = {
    "白羊": 0, "白羊座": 0, "牡羊": 0, "牡羊座": 0, "aries": 0,
    "金牛": 1, "金牛座": 1, "taurus": 1,
    "双子": 2, "双子座": 2, "gemini": 2,
    "巨蟹": 3, "巨蟹座": 3, "cancer": 3,
    "狮子": 4, "狮子座": 4, "leo": 4,
    "处女": 5, "处女座": 5, "室女": 5, "室女座": 5, "virgo": 5,
    "天秤": 6, "天秤座": 6, "天平": 6, "天平座": 6, "libra": 6,
    "天蝎": 7, "天蝎座": 7, "天蠍": 7, "天蠍座": 7, "scorpio": 7,
    "射手": 8, "射手座": 8, "人马": 8, "人马座": 8, "sagittarius": 8,
    "摩羯": 9, "摩羯座": 9, "魔羯": 9, "魔羯座": 9, "capricorn": 9,
    "水瓶": 10, "水瓶座": 10, "宝瓶": 10, "宝瓶座": 10, "aquarius": 10,
    "双鱼": 11, "双鱼座": 11, "pisces": 11,
}

CN_NUMS = {
    "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6,
    "七": 7, "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12,
}


def normalize_planet(raw: str) -> str:
    key = raw.strip().lower().replace(" ", "")
    if key in PLANET_ALIASES:
        return PLANET_ALIASES[key]
    raise ValueError(f"无法识别星体/交点: '{raw}'。支持如：太阳、月亮、水星、金星、火星、木星、土星、天王、海王、冥王、北交、南交。")


def normalize_sign(raw: str) -> int:
    key = raw.strip().lower().replace(" ", "")
    if key in SIGN_ALIASES:
        return SIGN_ALIASES[key]
    raise ValueError(f"无法识别星座: '{raw}'。支持十二星座名称，如：白羊、金牛、双子、处女、天蝎等。")


def normalize_house(raw: str) -> int:
    s = raw.strip().lower().replace("第", "").replace("宫", "").replace("宮", "").replace("house", "").replace("h", "").strip()
    if s.isdigit():
        val = int(s)
    elif s in CN_NUMS:
        val = CN_NUMS[s]
    else:
        raise ValueError(f"无法识别宫位: '{raw}'。请输入 1~12 的数字或中文宫位（如 7、7宫、第七宫）。")
    if not (1 <= val <= 12):
        raise ValueError(f"宫位必须在 1~12 之间，当前输入为: {val}")
    return val


def parse_compact_query(tokens: List[str]) -> Tuple[str, int, int]:
    joined = " ".join(tokens).strip()
    if len(tokens) >= 3:
        return normalize_planet(tokens[0]), normalize_sign(tokens[1]), normalize_house(tokens[2])

    planet_keys = sorted(PLANET_ALIASES.keys(), key=len, reverse=True)
    sign_keys = sorted(SIGN_ALIASES.keys(), key=len, reverse=True)

    s = joined.lower().replace(" ", "")
    matched_planet: Optional[str] = None
    rest = s
    for pk in planet_keys:
        if rest.startswith(pk):
            matched_planet = PLANET_ALIASES[pk]
            rest = rest[len(pk):]
            break

    matched_sign: Optional[int] = None
    if matched_planet:
        for sk in sign_keys:
            if rest.startswith(sk):
                matched_sign = SIGN_ALIASES[sk]
                rest = rest[len(sk):]
                break

    if matched_planet is not None and matched_sign is not None and rest:
        return matched_planet, matched_sign, normalize_house(rest)

    raise ValueError(f"请按 '星体 星座 宫位' 格式提供，例如：'火星 处女 5宫'（当前输入: '{joined}'）")


def get_house_strength(house: int) -> Tuple[str, str]:
    if house in (1, 4, 7, 10):
        return "角宫 / 始宫 (Angular)", "力量最强、显化迅速、事件摆在台面、主导感明显"
    if house in (2, 5, 8, 11):
        return "续宫 (Succedent)", "力量稳定持久、推进节奏偏稳或胶着、重资源与积累"
    return "果宫 (Cadent)", "力量偏散或居幕后、多变动过渡、易受客观环境牵制（6/12宫尤需防内耗阻力）"


def evaluate_dignity(planet_name: str, sign_name: str) -> Dict[str, str]:
    if planet_name in CLASSICAL_DIGNITIES:
        rules = CLASSICAL_DIGNITIES[planet_name]
        statuses = []
        if sign_name in rules["domicile"]:
            statuses.append("入庙 (Domicile)")
        if sign_name in rules["exaltation"]:
            statuses.append("耀升 / 旺 (Exaltation)")
        if sign_name in rules["detriment"]:
            statuses.append("失势 / 落 (Detriment)")
        if sign_name in rules["fall"]:
            statuses.append("落陷 / 陷 (Fall)")

        if not statuses:
            return {
                "status": "游走 (Peregrine)",
                "tier": "中性偏客场",
                "meaning": "无先天尊贵或落陷，如同客居异乡的旅人，发挥好坏高度依赖宫位环境与当事人主观操作。",
            }
        label = " + ".join(statuses)
        if any("入庙" in x or "耀升" in x for x in statuses):
            return {
                "status": label,
                "tier": "强势加分 (先天尊贵)",
                "meaning": "星体处于主场或受尊崇状态，能量顺畅、底气足、资源匹配，正面特质易自然显化。",
            }
        return {
            "status": label,
            "tier": "受阻磨合 (先天无力/逆风)",
            "meaning": "星体处于别扭或受限环境，容易发力过猛、事倍功半、心态拧巴或采取非常规手段，需格外注意方式方法。",
        }

    if planet_name in MODERN_RULERSHIPS:
        m = MODERN_RULERSHIPS[planet_name]
        if sign_name in m["domicile"]:
            st = "现代入庙共鸣"
        elif sign_name in m["detriment"]:
            st = "现代失势张力"
        else:
            st = "无古典庙旺（按三王星时代/心理特质解读）"
        return {
            "status": st,
            "tier": "外行星高阶能量",
            "meaning": m["note"],
        }

    if planet_name == "北交点":
        return {
            "status": "虚点（顺势扩张 / 进化方向）",
            "tier": "木星性质的放大与未来课题",
            "meaning": "代表需要跨出舒适区去拥抱的新方向、顺势增长点与未来红利，虽陌生但顺之有益。",
        }
    return {
        "status": "虚点（业力惯性 / 抽离放手）",
        "tier": "土星/消解性质的旧习与断舍离",
        "meaning": "代表过去熟悉的路径、执念、消耗或正在收尾的旧课题，提醒勿过度执着于惯性。",
    }


def analyze_combination(planet_name: str, sign_idx: int, house: int) -> Dict:
    p_tuple = next(p for p in PLANETS if p[0] == planet_name)
    s_tuple = SIGNS[sign_idx]
    sign_name, sign_glyph, sign_en, element, modality = s_tuple

    # Whole-Sign Virtual Chart Reconstruction:
    asc_idx = (sign_idx - (house - 1)) % 12
    virtual_chart = {}
    sign_to_house = {}
    for h in range(1, 13):
        h_sign_idx = (asc_idx + (h - 1)) % 12
        h_sign_name = SIGNS[h_sign_idx][0]
        virtual_chart[h] = h_sign_name
        sign_to_house[h_sign_name] = h

    flight_info = []
    if planet_name in CLASSICAL_DIGNITIES:
        ruled_signs = CLASSICAL_DIGNITIES[planet_name]["domicile"]
        from_houses = [sign_to_house[rs] for rs in ruled_signs]
        from_desc = "、".join([f"第{fh}宫（{virtual_chart[fh]}）" for fh in from_houses])
        flight_info.append(
            f"【古典飞星】{planet_name}守护{'/'.join(ruled_signs)}，在虚拟整宫盘中为 {from_desc} 宫主星 → 飞入 第{house}宫（{sign_name}）。"
        )
    elif planet_name in MODERN_RULERSHIPS:
        m_signs = MODERN_RULERSHIPS[planet_name]["domicile"]
        from_houses = [sign_to_house[rs] for rs in m_signs]
        from_desc = "、".join([f"第{fh}宫（{virtual_chart[fh]}）" for fh in from_houses])
        flight_info.append(
            f"【现代飞星参考】{planet_name}现代共管{'/'.join(m_signs)}，对应虚拟盘 {from_desc} 的课题 → 投射入 第{house}宫（{sign_name}）。"
        )
    else:
        opp_sign_idx = (sign_idx + 6) % 12
        opp_house = ((house - 1 + 6) % 12) + 1
        other_node = "南交点" if planet_name == "北交点" else "北交点"
        flight_info.append(
            f"【交点对冲轴线】{planet_name}落第{house}宫（{sign_name}），则对岸 {other_node} 必然落在 第{opp_house}宫（{SIGNS[opp_sign_idx][0]}）。"
            + (
                f" 提示：旧习/执念在第{house}宫（{sign_name}），真正的破局出路（北交解药）在第{opp_house}宫（{SIGNS[opp_sign_idx][0]}）！"
                if planet_name == "南交点"
                else f" 提示：需要告别第{opp_house}宫（{SIGNS[opp_sign_idx][0]}）的旧舒适区，勇敢迈向第{house}宫（{sign_name}）！"
            )
        )

    house_type, house_type_desc = get_house_strength(house)
    joy_house = PLANETARY_JOYS.get(planet_name)
    is_in_joy = joy_house == house
    joy_note = (
        f"★ 命中古典行星喜乐宫（{planet_name}喜乐于第{house}宫）！后天偶然尊贵加分，星体在该领域如鱼得水、极易发挥建设性作用。"
        if is_in_joy
        else (
            f"未落入古典喜乐宫（{planet_name}喜乐于第{joy_house}宫）。"
            if joy_house
            else "外行星/南北交点不适用古典七星喜乐宫。"
        )
    )

    dignity = evaluate_dignity(planet_name, sign_name)

    return {
        "dice": {
            "planet": f"{planet_name} {p_tuple[1]} ({p_tuple[2]})",
            "sign": f"{sign_name} {sign_glyph} ({sign_en})",
            "house": f"第{house}宫",
            "summary": f"{planet_name} · {sign_name} · 第{house}宫",
        },
        "sign_traits": {
            "element": element,
            "modality": modality,
        },
        "essential_dignity": dignity,
        "accidental_dignity": {
            "house_topic": HOUSE_TOPICS[house],
            "house_angularity": house_type,
            "house_angularity_meaning": house_type_desc,
            "planetary_joy": joy_note,
            "is_in_joy": is_in_joy,
        },
        "virtual_whole_sign_chart": {
            "virtual_ascendant_1st": virtual_chart[1],
            "virtual_descendant_7th": virtual_chart[7],
            "virtual_mc_10th": virtual_chart[10],
            "virtual_ic_4th": virtual_chart[4],
            "all_houses": {f"{h}宫": virtual_chart[h] for h in range(1, 13)},
            "flight_of_stars": flight_info,
        },
    }


def format_markdown(result: Dict, label: Optional[str] = None) -> str:
    header = f"### 🎲 {label + '：' if label else ''}{result['dice']['summary']}"
    d = result["essential_dignity"]
    acc = result["accidental_dignity"]
    vc = result["virtual_whole_sign_chart"]
    houses_line = " | ".join([f"{k}:{v[:2]}" for k, v in vc["all_houses"].items()])

    lines = [
        header,
        f"- **骰面组合**：{result['dice']['planet']} + {result['dice']['sign']} + {result['dice']['house']}",
        f"- **元素与节奏**：{result['sign_traits']['element']} × {result['sign_traits']['modality']}",
        f"- **先天尊贵度（星+座）**：**{d['status']}**（{d['tier']}）— {d['meaning']}",
        f"- **后天宫位力（星+宫）**：**{acc['house_angularity']}**（{acc['house_angularity_meaning']}）",
        f"  - 宫位议题：{acc['house_topic']}",
        f"  - 喜乐核查：{acc['planetary_joy']}",
        f"- **整宫制虚拟盘还原**：",
        f"  - 虚拟命宫(1宫/己方底色)：**{vc['virtual_ascendant_1st']}** ｜ 虚拟7宫(对方/合作方底色)：**{vc['virtual_descendant_7th']}**",
        f"  - 虚拟4宫(根基/结果)：**{vc['virtual_ic_4th']}** ｜ 虚拟10宫(公开导向/事业)：**{vc['virtual_mc_10th']}**",
        f"  - 十二宫速览：`{houses_line}`",
    ]
    for f_line in vc["flight_of_stars"]:
        lines.append(f"  - {f_line}")
    return "\n".join(lines)


def cmd_roll(args: argparse.Namespace) -> None:
    results = []
    for i in range(args.count):
        p = secrets.choice(PLANETS)
        s_idx = secrets.randbelow(12)
        h = secrets.randbelow(12) + 1
        res = analyze_combination(p[0], s_idx, h)
        label = args.labels[i] if args.labels and i < len(args.labels) else (f"第{i+1}组" if args.count > 1 else None)
        res["label"] = label
        results.append(res)

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print("\n\n".join(format_markdown(r, r.get("label")) for r in results))


def cmd_analyze(args: argparse.Namespace) -> None:
    planet_name, sign_idx, house = parse_compact_query(args.query)
    res = analyze_combination(planet_name, sign_idx, house)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(res))


def main() -> None:
    parser = argparse.ArgumentParser(description="占星骰子真随机投掷与飞星/尊贵度计算器")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_roll = subparsers.add_parser("roll", help="使用系统加密级真随机源摇占星骰子并自动排盘")
    p_roll.add_argument("--count", type=int, default=1, help="投掷组数（如二选一对比可设为 2）")
    p_roll.add_argument("--labels", nargs="*", help="每组骰子的标签名称")
    p_roll.add_argument("--json", action="store_true", help="输出 JSON 格式")
    p_roll.set_defaults(func=cmd_roll)

    p_analyze = subparsers.add_parser("analyze", help="解析已有占星骰子组合（如：火星 处女 5宫）")
    p_analyze.add_argument("query", nargs="+", help="星体 星座 宫位（支持空格分隔或紧凑输入）")
    p_analyze.add_argument("--json", action="store_true", help="输出 JSON 格式")
    p_analyze.set_defaults(func=cmd_analyze)

    args = parser.parse_args()
    try:
        args.func(args)
    except ValueError as exc:
        print(f"[输入错误] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
