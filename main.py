# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import warnings

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if (값 < 0 and 설정["이름"] != "소비기록") or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별 [합계, 건수, 최댓값]을 한 번 순회해 구한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]
        결과[분류][0] += 값
        결과[분류][1] += 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과


def CSV로_저장하기(합계, 저장_경로):
    """분류별 합계를 CSV 파일로 저장한다."""
    with open(저장_경로, mode="w", encoding="utf-8-sig", newline="") as 파일:
        기록기 = csv.writer(파일)
        기록기.writerow(["분류", "합계"])
        기록기.writerows(sorted(합계.items(), key=lambda 항목: -항목[1]))


def 그래프_저장하기(합계, 저장_경로):
    """분류별 합계를 막대그래프로 PNG 파일에 저장한다."""
    if not 합계:
        return False

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
    except ImportError:
        warnings.warn(
            "matplotlib이 없어 그래프 저장을 건너뜁니다.",
            RuntimeWarning,
            stacklevel=2,
        )
        return False

    설치된_글꼴 = {글꼴.name for 글꼴 in font_manager.fontManager.ttflist}
    한글_글꼴 = next(
        (
            글꼴
            for 글꼴 in ("Malgun Gothic", "NanumGothic", "AppleGothic")
            if 글꼴 in 설치된_글꼴
        ),
        None,
    )
    if 한글_글꼴:
        plt.rcParams["font.family"] = 한글_글꼴
    else:
        warnings.warn(
            "사용 가능한 한글 글꼴을 찾지 못했습니다.",
            RuntimeWarning,
            stacklevel=2,
        )
    plt.rcParams["axes.unicode_minus"] = False

    항목들 = sorted(합계.items(), key=lambda 항목: -항목[1])
    분류들, 금액들 = zip(*항목들)
    그림, 축 = plt.subplots()
    축.bar(분류들, 금액들)
    축.set_title("분류별 합계")
    축.set_xlabel("분류")
    축.set_ylabel("합계")
    plt.setp(축.get_xticklabels(), rotation=45, ha="right")
    그림.tight_layout()
    try:
        그림.savefig(저장_경로, bbox_inches="tight")
    finally:
        plt.close(그림)
    return True


def 표_찍기(제목, 표, 단위=""):
    """분류별 통계 하나를 큰 값부터 표 형태로 출력한다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    묶인값 = 묶기(남김)

    표_찍기("분류별 합계", {k: v[0] for k, v in 묶인값.items()}, 설정["단위"])
    표_찍기("분류별 건수", {k: v[1] for k, v in 묶인값.items()}, "건")
    표_찍기("분류별 최댓값", {k: v[2] for k, v in 묶인값.items()}, 설정["단위"])

    print()
    전체건수 = sum(통계[1] for 통계 in 묶인값.values())
    if 전체건수 > 0:
        전체합 = sum(통계[0] for 통계 in 묶인값.values())
        print("전체 평균: %.1f %s" % (전체합 / 전체건수, 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

    CSV로_저장하기(
        {분류: 통계[0] for 분류, 통계 in 묶인값.items()},
        "분류별_합계.csv",
    )
    그래프_저장하기(
        {분류: 통계[0] for 분류, 통계 in 묶인값.items()},
        "분류별_합계.png",
    )


def main():
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)


if __name__ == "__main__":
    main()
